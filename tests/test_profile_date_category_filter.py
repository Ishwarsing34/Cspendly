"""Tests for spec .claude/specs/profile-date-category-filter.md.

Covers the spec requirements that tests/test_profile_filter.py and tests/test_expenses.py
do not already cover: the edge-case table (Section 12), acceptance criteria (Section 15),
security (Section 11), accessibility (Section 9) and the expense table index (Section 7).
"""
import re
import sqlite3
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from starlette.datastructures import QueryParams

import app as app_module
import database.db as db
from app import EXPENSE_CATEGORIES, EXPENSE_LIST_LIMIT, _parse_expense_filter
from helpers import EMAIL, OTHER_EMAIL, add, count_line, login, new_user, row_dates, uid



# ---------------------------------------------------------------- parser (unit)

@pytest.mark.parametrize("value", ["2026-02-30", "2025-02-29", "2026-01-01T00:00", "01-12-2026"])
def test_parse_rejects_start_values_that_are_not_real_iso_dates(value):
    filters, errors = _parse_expense_filter(QueryParams([("start", value)]))
    assert errors == ["Start date must be a valid date."]
    assert filters["start_date"] is None


@pytest.mark.parametrize("value", ["2026-13-01", "abc", "2026-02-30"])
def test_parse_rejects_malformed_end_date(value):
    filters, errors = _parse_expense_filter(QueryParams([("end", value)]))
    assert errors == ["End date must be a valid date."]
    assert filters["end_date"] is None


def test_parse_accepts_start_without_end():
    filters, errors = _parse_expense_filter(QueryParams([("start", "2026-01-01")]))
    assert errors == []
    assert filters["start_date"].isoformat() == "2026-01-01"
    assert filters["end_date"] is None


def test_parse_accepts_end_without_start():
    filters, errors = _parse_expense_filter(QueryParams([("end", "2026-01-31")]))
    assert errors == []
    assert filters["start_date"] is None
    assert filters["end_date"].isoformat() == "2026-01-31"


@pytest.mark.parametrize("value", ["food", "FOOD", " Food", "Food "])
def test_parse_category_must_match_the_allowlist_exactly(value):
    filters, errors = _parse_expense_filter(QueryParams([("category", value)]))
    assert errors == []
    assert filters["categories"] == []


# ---------------------------------------------------------------- data layer (unit)

def test_get_user_expenses_start_only_includes_that_day_and_later(db_path):
    me = new_user(db_path)
    add(db_path, me, 1, "Food", "2025-12-31")
    add(db_path, me, 2, "Food", "2026-01-01")
    add(db_path, me, 4, "Food", "2026-06-01")
    result = db.get_user_expenses(me, start="2026-01-01", path=db_path)
    assert result["count"] == 2
    assert result["total_cents"] == 600


def test_get_user_expenses_end_only_includes_that_day_and_earlier(db_path):
    me = new_user(db_path)
    add(db_path, me, 1, "Food", "2025-12-31")
    add(db_path, me, 2, "Food", "2026-01-01")
    add(db_path, me, 4, "Food", "2026-01-02")
    result = db.get_user_expenses(me, end="2026-01-01", path=db_path)
    assert result["count"] == 2
    assert result["total_cents"] == 300


def test_get_user_expenses_single_day_range_returns_only_that_day(db_path):
    me = new_user(db_path)
    add(db_path, me, 1, "Food", "2026-01-04")
    add(db_path, me, 2, "Food", "2026-01-05")
    add(db_path, me, 4, "Food", "2026-01-06")
    result = db.get_user_expenses(me, start="2026-01-05", end="2026-01-05", path=db_path)
    assert result["count"] == 1
    assert [row["date"] for row in result["rows"]] == ["2026-01-05"]


def test_get_user_expenses_limit_applies_after_filter_while_count_and_total_cover_all(db_path):
    me = new_user(db_path)
    for day in range(1, 13):
        add(db_path, me, 10, "Food", f"2026-01-{day:02d}")
    add(db_path, me, 500, "Bills", "2026-01-05")
    result = db.get_user_expenses(me, categories=["Food"], limit=5, path=db_path)
    assert len(result["rows"]) == 5
    assert all(row["category"] == "Food" for row in result["rows"])
    assert result["count"] == 12
    assert result["total_cents"] == 12000


def test_get_user_expenses_ignores_other_users_rows_under_every_filter(db_path):
    me = new_user(db_path)
    other = new_user(db_path, email=OTHER_EMAIL, name="Grace")
    add(db_path, other, 999, "Food", "2026-01-10")
    add(db_path, me, 5, "Food", "2026-01-10")
    result = db.get_user_expenses(
        me, start="2026-01-01", end="2026-01-31", categories=["Food"], path=db_path
    )
    assert result["count"] == 1
    assert result["total_cents"] == 500


def test_expenses_index_on_user_id_and_date_exists(db_path):
    conn = sqlite3.connect(db_path)
    try:
        columns = [row[2] for row in conn.execute("PRAGMA index_info('idx_expenses_user_date')")]
    finally:
        conn.close()
    assert columns == ["user_id", "date"]


# ---------------------------------------------------------------- page (happy path)

def test_start_only_shows_expenses_on_or_after_start(seeded):
    response = seeded.get("/profile?start=2026-02-01")
    assert response.status_code == 200
    assert row_dates(response.text) == ["10 Feb 2026", "1 Feb 2026"]
    assert "₹100.00" in response.text


def test_end_only_shows_expenses_on_or_before_end(seeded):
    response = seeded.get("/profile?end=2026-01-15")
    assert response.status_code == 200
    assert row_dates(response.text) == ["15 Jan 2026", "5 Jan 2026"]
    assert "₹350.00" in response.text


def test_single_day_range_shows_only_that_day(seeded):
    response = seeded.get("/profile?start=2026-01-15&end=2026-01-15")
    assert row_dates(response.text) == ["15 Jan 2026"]
    assert count_line(1) in response.text


def test_unknown_category_is_dropped_and_the_valid_one_still_filters(seeded):
    response = seeded.get("/profile?category=Hacking&category=Food")
    assert response.status_code == 200
    assert count_line(2) in response.text
    assert "₹160.00" in response.text
    assert "Hacking" not in response.text


def test_unknown_category_does_not_cancel_the_date_filter(seeded):
    response = seeded.get("/profile?start=2026-02-01&category=Hacking")
    assert response.status_code == 200
    assert count_line(2) in response.text
    assert "₹100.00" in response.text


def test_every_allowlisted_category_has_a_checkbox(signed_in):
    response = signed_in.get("/profile")
    for category in EXPENSE_CATEGORIES:
        assert re.search(rf'name="category"\s+value="{category}"', response.text)


def test_selected_categories_are_checked_and_others_are_not(seeded):
    response = seeded.get("/profile?category=Food&category=Bills")
    assert re.search(r'value="Food"\s+checked', response.text)
    assert re.search(r'value="Bills"\s+checked', response.text)
    assert not re.search(r'value="Transport"\s+checked', response.text)


def test_end_date_is_kept_in_the_form(seeded):
    response = seeded.get("/profile?end=2026-01-31")
    assert 'value="2026-01-31"' in response.text


def test_total_has_no_floating_point_drift(signed_in, db_path):
    me = uid(db_path)
    add(db_path, me, 0.1, "Food", "2026-01-01")
    add(db_path, me, 0.2, "Food", "2026-01-02")
    response = signed_in.get("/profile")
    assert "₹0.30" in response.text


def test_large_amount_is_formatted_with_separators_and_two_decimals(signed_in, db_path):
    add(db_path, uid(db_path), 1234567.5, "Shopping", "2026-01-01", "Laptop")
    response = signed_in.get("/profile")
    assert response.status_code == 200
    assert "₹1,234,567.50" in response.text


def test_capped_filtered_view_counts_only_matching_rows(signed_in, db_path):
    me = uid(db_path)
    total_matches = EXPENSE_LIST_LIMIT + 5
    for i in range(total_matches):
        add(db_path, me, 1.0, "Food", (date(2026, 1, 1) + timedelta(days=i)).isoformat())
    add(db_path, me, 500.0, "Bills", "2026-01-02")

    response = signed_in.get("/profile?category=Food")
    assert f"Showing the {EXPENSE_LIST_LIMIT} most recent of {total_matches} matching expenses." in response.text
    assert count_line(total_matches) in response.text
    assert f"₹{total_matches:,.2f}" in response.text
    assert len(row_dates(response.text)) == EXPENSE_LIST_LIMIT
    assert "₹500.00" not in response.text


def test_capped_table_shows_the_newest_rows_and_drops_the_oldest(signed_in, db_path):
    me = uid(db_path)
    for i in range(EXPENSE_LIST_LIMIT + 5):
        add(db_path, me, 1.0, "Food", (date(2026, 1, 1) + timedelta(days=i)).isoformat())
    dates = row_dates(signed_in.get("/profile").text)
    assert "1 Jan 2026" not in dates
    assert "6 Jan 2026" in dates


def test_profile_reflects_expenses_written_after_an_earlier_view(signed_in, db_path):
    assert "You have not added any expenses yet." in signed_in.get("/profile").text
    add(db_path, uid(db_path), 12.5, "Food", "2026-01-01", "Late entry")
    response = signed_in.get("/profile")
    assert "Late entry" in response.text
    assert "₹12.50" in response.text


def test_table_caption_names_the_active_filter(seeded):
    response = seeded.get("/profile?start=2026-02-01&category=Food")
    caption = re.search(r"<caption>(.*?)</caption>", response.text, re.S).group(1)
    assert "1 Feb 2026" in caption
    assert "Food" in caption


def test_filter_form_submits_with_get_to_profile_and_clear_links_to_profile(signed_in):
    response = signed_in.get("/profile")
    assert '<form method="get" action="/profile"' in response.text
    assert 'href="/profile">Clear</a>' in response.text


def test_filter_form_has_no_inline_javascript_handlers(signed_in):
    response = signed_in.get("/profile")
    form = re.search(r"<form.*?</form>", response.text, re.S).group(0)
    assert not re.search(r"\son[a-z]+=", form)


# ---------------------------------------------------------------- access control

ISOLATION_CASES = [
    ("", 2),
    ("?start=2026-01-01", 2),
    ("?end=2026-01-31", 1),
    ("?start=2026-01-01&end=2026-01-31", 1),
    ("?category=Food", 1),
    ("?start=2026-01-01&end=2026-01-31&category=Food", 1),
    ("?category=Bills&category=Food", 2),
    ("?start=2026-03-01&category=Food", 0),
    ("?start=2027-01-01", 0),
]


@pytest.mark.parametrize("query, expected", ISOLATION_CASES)
def test_other_users_expenses_never_appear_under_any_filter(signed_in, db_path, query, expected):
    me = uid(db_path)
    other = new_user(db_path, email=OTHER_EMAIL, name="Grace")
    add(db_path, me, 5, "Food", "2026-01-10", "Ada lunch")
    add(db_path, me, 7, "Bills", "2026-03-10", "Ada bills")
    add(db_path, other, 999, "Food", "2026-01-10", "Grace secret")
    add(db_path, other, 888, "Bills", "2026-03-10", "Grace bills")

    response = signed_in.get(f"/profile{query}")
    assert response.status_code == 200
    assert count_line(expected) in response.text
    assert "Grace" not in response.text
    assert "₹999.00" not in response.text
    assert "₹888.00" not in response.text


@pytest.mark.parametrize("query", ["?start=abc", "?end=2026-01-31&category=Food", "?category=Hacking"])
def test_anonymous_filtered_request_redirects_to_login(client, db_path, query):
    response = client.get(f"/profile{query}")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_expired_session_with_a_filter_redirects_to_login(signed_in, db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE sessions SET expires_at = '2000-01-01 00:00:00'")
    conn.commit()
    conn.close()
    response = signed_in.get("/profile?start=2026-01-01")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_tampered_session_cookie_with_a_filter_redirects_to_login(make_client):
    client = make_client()
    client.cookies.set("session", "forged-token-value")
    response = client.get("/profile?category=Food")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


# ---------------------------------------------------------------- security

def test_expense_description_html_is_escaped_in_the_table(signed_in, db_path):
    add(db_path, uid(db_path), 5, "Food", "2026-01-01", "<b>bold</b>")
    text = signed_in.get("/profile").text
    assert "<b>bold</b>" not in text
    assert "&lt;b&gt;bold&lt;/b&gt;" in text


def test_end_value_is_escaped_when_echoed_back_into_the_form(seeded):
    payload = '"><img src=x onerror=alert(1)>'
    response = seeded.get("/profile", params={"end": payload})
    assert response.status_code == 200
    assert "<img src=x onerror=alert(1)>" not in response.text
    assert '"><img' not in response.text


def test_password_hash_never_appears_in_profile_responses(seeded, db_path):
    conn = sqlite3.connect(db_path)
    stored_hash = conn.execute("SELECT password_hash FROM users WHERE email = ?", (EMAIL,)).fetchone()[0]
    conn.close()
    assert stored_hash
    for url in ("/profile", "/profile?start=2026-01-01&end=2026-01-31&category=Food", "/profile?start=abc"):
        assert stored_hash not in seeded.get(url).text


@pytest.mark.parametrize(
    "query",
    [
        "start=2026-01-01' OR '1'='1",
        "end=2026-12-31'; DROP TABLE expenses; --",
        "category=Food' OR '1'='1",
        "category=Food)%20UNION%20SELECT%20password_hash,1,1,1,1--",
    ],
)
def test_sql_text_in_filters_is_treated_as_data(seeded, db_path, query):
    other = new_user(db_path, email=OTHER_EMAIL, name="Grace")
    add(db_path, other, 999, "Food", "2026-01-10", "Grace secret")

    response = seeded.get(f"/profile?{query}")
    assert response.status_code == 200
    assert "Grace secret" not in response.text
    assert "₹999.00" not in response.text
    # Each of these inputs is rejected or dropped, so the page shows the owner's four rows and the table still exists.
    assert count_line(4) in response.text


@pytest.mark.parametrize("query", ["", "?start=abc", "?start=2026-03-01&end=2026-01-01"])
def test_profile_is_never_cached_whatever_the_filter(seeded, query):
    assert seeded.get(f"/profile{query}").headers["cache-control"] == "private, no-store"


# ---------------------------------------------------------------- edge cases and errors

@pytest.mark.parametrize(
    "query, message, value",
    [
        ("end=2026-13-01", "End date must be a valid date.", "2026-13-01"),
        ("end=abc", "End date must be a valid date.", "abc"),
        ("start=2026-13-01", "Start date must be a valid date.", "2026-13-01"),
    ],
)
def test_malformed_date_shows_error_keeps_input_and_lists_all_rows(seeded, query, message, value):
    response = seeded.get(f"/profile?{query}")
    assert response.status_code == 200
    assert message in response.text
    assert f'value="{value}"' in response.text
    assert count_line(4) in response.text
    assert "No expenses match this filter" not in response.text


def test_duplicate_end_parameter_uses_the_last_value(seeded):
    response = seeded.get("/profile?end=2026-01-01&end=2026-02-28")
    assert count_line(4) in response.text
    assert 'value="2026-02-28"' in response.text


def test_expense_without_description_shows_a_dash(signed_in, db_path):
    add(db_path, uid(db_path), 5, "Food", "2026-01-01", "")
    assert "<td>—</td>" in signed_in.get("/profile").text


def test_database_error_returns_500_without_a_partial_profile(signed_in, db_path, monkeypatch):
    client = TestClient(app_module.app, follow_redirects=False, raise_server_exceptions=False)
    assert login(client).status_code == 303

    def broken(*args, **kwargs):
        raise sqlite3.OperationalError("unable to open database file")

    monkeypatch.setattr(app_module, "get_user_expenses", broken)
    response = client.get("/profile?category=Food")
    assert response.status_code == 500
    assert "Your profile" not in response.text
    assert "expense-table" not in response.text


def test_no_expenses_summary_shows_a_zero_total(signed_in):
    # Spec Section 12: "User has no expenses | Empty-state message; total shows 0".
    response = signed_in.get("/profile")
    assert "₹0.00" in response.text


# ---------------------------------------------------------------- accessibility

def test_date_inputs_have_visible_labels(signed_in):
    text = signed_in.get("/profile").text
    assert re.search(r'<label for="start">[^<]+</label>', text)
    assert re.search(r'<label for="end">[^<]+</label>', text)
    assert 'id="start"' in text
    assert 'id="end"' in text


def test_categories_are_grouped_in_a_fieldset_with_a_legend(signed_in):
    text = signed_in.get("/profile").text
    assert re.search(r"<fieldset[^>]*>\s*<legend>Categories</legend>", text)


def test_error_is_announced_with_role_alert_and_valid_filter_is_not(seeded):
    assert 'role="alert"' in seeded.get("/profile?start=abc").text
    assert 'role="alert"' not in seeded.get("/profile?start=2026-01-01").text


def test_results_table_has_caption_and_column_header_scopes(seeded):
    text = seeded.get("/profile").text
    assert "<caption>" in text
    for header in ("Date", "Category", "Description"):
        assert re.search(rf'<th scope="col">{header}</th>', text)
    assert re.search(r'<th scope="col" class="num">Amount</th>', text)


def test_date_error_also_ignores_the_category_filter_but_keeps_the_selection(seeded):
    response = seeded.get("/profile?start=abc&category=Food")
    assert response.status_code == 200
    assert count_line(4) in response.text
    assert "Electricity" in response.text
    assert re.search(r'value="Food"\s+checked', response.text)
