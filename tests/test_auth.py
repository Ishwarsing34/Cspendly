import sqlite3

import pytest

from auth import hash_token
import database.db as db

PASSWORD = "correct-horse-1"
EMAIL = "ada@example.test"


def register(client, email=EMAIL, password=PASSWORD, name="Ada Lovelace"):
    return client.post("/register", data={"name": name, "email": email, "password": password})


def login(client, email=EMAIL, password=PASSWORD):
    return client.post("/login", data={"email": email, "password": password})


def session_cookie(client):
    return client.cookies.get("session")


@pytest.fixture
def registered(client):
    """A registered user with no active session."""
    assert register(client).status_code == 303
    return client


# ---------------------------------------------------------------- login / cookie

def test_login_sets_httponly_samesite_session_cookie_and_redirects(registered):
    resp = login(registered)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/profile"
    set_cookie = resp.headers["set-cookie"].lower()
    assert "session=" in set_cookie
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "path=/" in set_cookie


def test_session_is_stored_only_as_a_hash(registered, db_path):
    login(registered)
    token = session_cookie(registered)
    assert token

    conn = sqlite3.connect(db_path)
    rows = conn.execute("SELECT token_hash FROM sessions").fetchall()
    conn.close()

    assert rows == [(hash_token(token),)]
    assert token not in [r[0] for r in rows]


def test_wrong_password_and_unknown_email_return_same_401(registered):
    wrong_pw = login(registered, password="not-the-password")
    unknown = login(registered, email="nobody@example.test")

    assert wrong_pw.status_code == unknown.status_code == 401
    assert "Invalid email or password." in wrong_pw.text
    assert "Invalid email or password." in unknown.text
    assert session_cookie(registered) is None


def test_login_issues_a_new_token_and_retires_the_old_one(registered):
    login(registered)
    first = session_cookie(registered)

    login(registered)  # presents the first cookie again
    second = session_cookie(registered)

    assert second and second != first
    # The old token no longer grants access.
    registered.cookies.set("session", first)
    assert registered.get("/profile").status_code == 303


# ---------------------------------------------------------------- route protection

def test_profile_redirects_anonymous_users_to_login(client):
    resp = client.get("/profile")
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_profile_is_available_after_login(registered):
    login(registered)
    resp = registered.get("/profile")
    assert resp.status_code == 200
    assert "Your profile" in resp.text  # profile page replaces the Step 4 placeholder


@pytest.mark.parametrize("path", ["/expenses/add", "/expenses/1/edit", "/expenses/1/delete"])
def test_expense_routes_require_login(client, path):
    resp = client.get(path)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_signed_in_user_is_redirected_away_from_login_and_register(registered):
    login(registered)
    assert registered.get("/login").headers["location"] == "/profile"
    assert registered.get("/register").headers["location"] == "/profile"


def test_public_pages_remain_public(client):
    for path in ["/", "/login", "/register", "/terms", "/privacy"]:
        assert client.get(path).status_code == 200


# ---------------------------------------------------------------- logout

def test_logout_invalidates_the_session_on_the_server(registered):
    login(registered)
    old = session_cookie(registered)

    resp = registered.get("/logout")
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"

    # Replay the old cookie: it must no longer work.
    registered.cookies.set("session", old)
    assert registered.get("/profile").status_code == 303


def test_logout_without_a_session_is_harmless(client):
    resp = client.get("/logout")
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_logout_twice_is_harmless(registered):
    login(registered)
    registered.get("/logout")
    assert registered.get("/logout").status_code == 303


# ---------------------------------------------------------------- expiry

def test_expired_session_is_not_honoured(registered, db_path):
    login(registered)
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE sessions SET expires_at = '2000-01-01 00:00:00'")
    conn.commit()
    conn.close()

    assert registered.get("/profile").status_code == 303


def test_login_prunes_expired_sessions(registered, db_path):
    login(registered)
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE sessions SET expires_at = '2000-01-01 00:00:00'")
    conn.commit()
    conn.close()

    login(registered)  # triggers pruning

    conn = sqlite3.connect(db_path)
    count = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    conn.close()
    assert count == 1  # only the fresh session remains


def test_tampered_cookie_is_anonymous(registered):
    registered.cookies.set("session", "not-a-real-token")
    assert registered.get("/profile").status_code == 303


# ---------------------------------------------------------------- multi-device

def test_sessions_on_two_devices_are_independent(registered, make_client):
    login(registered)
    other = make_client()
    login(other)

    registered.get("/logout")

    assert registered.get("/profile").status_code == 303
    assert other.get("/profile").status_code == 200


# ---------------------------------------------------------------- navigation

def test_nav_shows_sign_in_when_anonymous(client):
    html = client.get("/").text
    assert "Sign in" in html
    assert "Sign out" not in html


def test_nav_shows_name_and_sign_out_when_signed_in(registered):
    login(registered)
    html = registered.get("/").text
    assert "Ada Lovelace" in html
    assert "Sign out" in html
    assert 'class="nav-cta"' not in html  # the navbar's "Get started" button is hidden


def test_register_success_still_redirects_to_login(client):
    resp = register(client)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"
