import sqlite3

import pytest

from app import _format_member_since, _initials

PASSWORD = "correct-horse-1"
EMAIL = "ada@example.test"
NAME = "Ada Lovelace"


def register(client, email=EMAIL, password=PASSWORD, name=NAME):
    return client.post("/register", data={"name": name, "email": email, "password": password})


def login(client, email=EMAIL, password=PASSWORD):
    return client.post("/login", data={"email": email, "password": password})


def set_created_at(db_path, email, value):
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE users SET created_at = ? WHERE email = ?", (value, email))
    conn.commit()
    conn.close()


def read_password_hash(db_path, email):
    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT password_hash FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row[0]


@pytest.fixture
def signed_in(client, db_path):
    """Registered and signed in, with a fixed created_at so the date is predictable."""
    assert register(client).status_code == 303
    set_created_at(db_path, EMAIL, "2026-12-13 07:06:17")
    assert login(client).status_code == 303
    return client


# ---------------------------------------------------------------- helpers (unit)

def test_format_member_since_uses_day_month_year():
    assert _format_member_since("2026-12-13 07:06:17") == "13 December 2026"


def test_format_member_since_single_digit_day_has_no_leading_zero():
    # Guards against %-d, which does not work on Windows.
    assert _format_member_since("2026-01-05 00:00:00") == "5 January 2026"


@pytest.mark.parametrize("value", ["", "garbage", None, "2026-13-45 99:99:99"])
def test_format_member_since_returns_unknown_for_bad_input(value):
    assert _format_member_since(value) == "Unknown"


@pytest.mark.parametrize(
    "name, expected",
    [
        ("Aarav Sharma", "AS"),
        ("Madonna", "M"),
        ("Mary Ann Smith", "MS"),
        ("  ", "?"),
        ("", "?"),
        (None, "?"),
    ],
)
def test_initials(name, expected):
    assert _initials(name) == expected


# ---------------------------------------------------------------- route (integration)

def test_anonymous_profile_redirects_to_login(client):
    resp = client.get("/profile")
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_signed_in_profile_shows_name_email_and_member_since(signed_in):
    resp = signed_in.get("/profile")
    assert resp.status_code == 200
    assert NAME in resp.text
    assert EMAIL in resp.text
    assert "13 December 2026" in resp.text


def test_profile_response_is_not_cacheable(signed_in):
    resp = signed_in.get("/profile")
    assert resp.headers["cache-control"] == "private, no-store"


def test_profile_never_renders_the_password_hash(signed_in, db_path):
    stored_hash = read_password_hash(db_path, EMAIL)
    assert stored_hash not in signed_in.get("/profile").text


def test_each_user_sees_only_their_own_profile(client, make_client, db_path):
    register(client, email="ada@example.test", name="Ada Lovelace")
    register(client, email="ben@example.test", name="Ben Carter")
    login(client, email="ada@example.test")

    other = make_client()
    login(other, email="ben@example.test")

    ada_page = client.get("/profile").text
    ben_page = other.get("/profile").text

    assert "ada@example.test" in ada_page and "Ada Lovelace" in ada_page
    assert "ben@example.test" not in ada_page and "Ben Carter" not in ada_page
    assert "ben@example.test" in ben_page and "Ben Carter" in ben_page
    assert "ada@example.test" not in ben_page and "Ada Lovelace" not in ben_page


def test_expired_session_cannot_open_profile(signed_in, db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE sessions SET expires_at = '2000-01-01 00:00:00'")
    conn.commit()
    conn.close()

    resp = signed_in.get("/profile")
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_name_containing_html_is_escaped(client, db_path):
    payload = "<script>alert(1)</script>"
    register(client, name=payload)
    login(client)

    html = client.get("/profile").text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html


def test_malformed_created_at_shows_unknown_and_still_renders(signed_in, db_path):
    set_created_at(db_path, EMAIL, "not a date")

    resp = signed_in.get("/profile")
    assert resp.status_code == 200
    assert 'class="profile-unknown"' in resp.text


def test_profile_page_structure(signed_in):
    html = signed_in.get("/profile").text
    assert html.count("<h1") == 1
    assert "<dl" in html
    assert html.count("<dt>") == 3
    assert 'class="btn-ghost profile-signout"' in html
    assert 'href="/logout"' in html


def test_nav_sign_out_link_has_class_for_mobile_rule(signed_in):
    assert 'class="nav-signout"' in signed_in.get("/").text
