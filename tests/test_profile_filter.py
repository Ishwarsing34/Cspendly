import re

import pytest
from starlette.datastructures import QueryParams

import database.db as db
from app import _parse_expense_filter
from helpers import OTHER_EMAIL, add, login, new_user, register, row_dates, uid


# ---------------------------------------------------------------- parser (unit)

def test_parse_no_parameters_means_no_filter():
    filters, errors = _parse_expense_filter(QueryParams([]))
    assert errors == []
    assert filters["start_date"] is None and filters["end_date"] is None
    assert filters["categories"] == []


def test_parse_valid_range_and_categories():
    args = QueryParams([("start", "2026-01-01"), ("end", "2026-01-31"), ("category", "Food")])
    filters, errors = _parse_expense_filter(args)
    assert errors == []
    assert filters["start_date"].isoformat() == "2026-01-01"
    assert filters["end_date"].isoformat() == "2026-01-31"
    assert filters["categories"] == ["Food"]


@pytest.mark.parametrize("value", ["2026-13-01", "abc", "10/12/2026", "20261210", "2026-1-5"])
def test_parse_rejects_malformed_dates(value):
    filters, errors = _parse_expense_filter(QueryParams([("start", value)]))
    assert errors == ["Start date must be a valid date."]
    assert filters["start_date"] is None


def test_parse_rejects_start_after_end():
    args = QueryParams([("start", "2026-02-01"), ("end", "2026-01-01")])
    filters, errors = _parse_expense_filter(args)
    assert errors == ["Start date must be on or before the end date."]
    assert filters["start_date"] is None and filters["end_date"] is None


def test_parse_accepts_start_equal_to_end():
    args = QueryParams([("start", "2026-01-05"), ("end", "2026-01-05")])
    _, errors = _parse_expense_filter(args)
    assert errors == []


def test_parse_drops_unknown_categories():
    args = QueryParams([("category", "Hacking"), ("category", "Food")])
    filters, errors = _parse_expense_filter(args)
    assert errors == []
    assert filters["categories"] == ["Food"]


# ---------------------------------------------------------------- data layer (unit)

def test_get_user_expenses_bounds_are_inclusive(db_path):
    me = new_user(db_path)
    add(db_path, me, 1, "Food", "2026-01-01")
    add(db_path, me, 2, "Food", "2026-01-31")
    add(db_path, me, 3, "Food", "2026-02-01")
    result = db.get_user_expenses(me, start="2026-01-01", end="2026-01-31", path=db_path)
    assert result["count"] == 2
    assert result["total_cents"] == 300


def test_get_user_expenses_categories_combine_with_or_and_dates_with_and(db_path):
    me = new_user(db_path)
    add(db_path, me, 1, "Food", "2026-01-10")
    add(db_path, me, 2, "Bills", "2026-01-10")
    add(db_path, me, 4, "Transport", "2026-01-10")
    add(db_path, me, 8, "Food", "2026-03-10")
    result = db.get_user_expenses(
        me, start="2026-01-01", end="2026-01-31", categories=["Food", "Bills"], path=db_path
    )
    assert result["count"] == 2
    assert result["total_cents"] == 300


def test_get_user_expenses_empty_category_list_means_no_category_filter(db_path):
    me = new_user(db_path)
    add(db_path, me, 1, "Food", "2026-01-10")
    add(db_path, me, 2, "Bills", "2026-01-10")
    assert db.get_user_expenses(me, categories=[], path=db_path)["count"] == 2


def test_get_user_expenses_orders_newest_first_then_id_desc(db_path):
    me = new_user(db_path)
    first = add(db_path, me, 1, "Food", "2026-01-10")
    second = add(db_path, me, 2, "Food", "2026-01-10")
    third = add(db_path, me, 3, "Food", "2026-01-12")
    ids = [row["id"] for row in db.get_user_expenses(me, path=db_path)["rows"]]
    assert ids == [third, second, first]


def test_get_user_expenses_limit_caps_rows_but_not_count_or_total(db_path):
    me = new_user(db_path)
    for day in range(1, 11):
        add(db_path, me, 10, "Food", f"2026-01-{day:02d}")
    result = db.get_user_expenses(me, limit=4, path=db_path)
    assert len(result["rows"]) == 4
    assert result["count"] == 10
    assert result["total_cents"] == 10000


# ---------------------------------------------------------------- page (integration)

def test_anonymous_filtered_profile_redirects_to_login(client, db_path):
    response = client.get("/profile?start=2026-01-01")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_no_filter_shows_all_expenses_and_total(seeded):
    response = seeded.get("/profile")
    assert response.status_code == 200
    assert "4 expenses" in response.text
    assert "₹450.00" in response.text
    assert row_dates(response.text) == ["10 Feb 2026", "1 Feb 2026", "15 Jan 2026", "5 Jan 2026"]


def test_date_range_filters_rows_and_total(seeded):
    response = seeded.get("/profile?start=2026-02-01&end=2026-02-28")
    assert response.status_code == 200
    assert "2 expenses" in response.text
    assert "₹100.00" in response.text
    assert row_dates(response.text) == ["10 Feb 2026", "1 Feb 2026"]


def test_category_filter_shows_only_selected_categories(seeded):
    response = seeded.get("/profile?category=Food")
    assert "2 expenses" in response.text
    assert "₹160.00" in response.text
    assert "Electricity" not in response.text


def test_date_and_category_filters_combine(seeded):
    response = seeded.get("/profile?start=2026-01-01&end=2026-01-31&category=Food&category=Bills")
    assert "2 expenses" in response.text
    assert "₹350.00" in response.text


def test_filtered_page_keeps_selected_values_in_form(seeded):
    response = seeded.get("/profile?start=2026-02-01&category=Bills")
    assert 'value="2026-02-01"' in response.text
    assert re.search(r'value="Bills"\s+checked', response.text)
    assert not re.search(r'value="Food"\s+checked', response.text)


def test_invalid_dates_show_error_and_unfiltered_rows(seeded):
    response = seeded.get("/profile?start=2026-03-01&end=2026-01-01")
    assert response.status_code == 200
    assert "Start date must be on or before the end date." in response.text
    assert "Showing all of your expenses instead." in response.text
    assert "4 expenses" in response.text
    assert 'value="2026-03-01"' in response.text


def test_unknown_category_is_ignored_and_not_rendered(seeded):
    response = seeded.get("/profile?category=Hacking%3Cscript%3E")
    assert response.status_code == 200
    assert "Hacking" not in response.text
    # The only filter value was dropped, so no filter is active and all expenses are listed.
    assert "4 expenses" in response.text
    assert "No expenses match this filter" not in response.text


def test_script_in_date_text_is_escaped(seeded):
    response = seeded.get("/profile?start=%3Cscript%3Ealert(1)%3C%2Fscript%3E")
    assert response.status_code == 200
    assert "<script>alert(1)</script>" not in response.text


def test_empty_state_when_user_has_no_expenses(signed_in):
    response = signed_in.get("/profile")
    assert "You have not added any expenses yet." in response.text


def test_no_match_message_when_filter_matches_nothing(seeded):
    response = seeded.get("/profile?start=2025-01-01&end=2025-01-31")
    assert "No expenses match this filter." in response.text
    assert "0 expenses" in response.text
    assert "₹0.00" in response.text


def test_duplicate_start_parameter_uses_last_value(seeded):
    response = seeded.get("/profile?start=2026-01-01&start=2026-02-01")
    assert 'value="2026-02-01"' in response.text
    assert "2 expenses" in response.text


def test_user_id_in_query_string_is_ignored(client, db_path):
    register(client, email=OTHER_EMAIL, name="Grace")
    add(db_path, uid(db_path, OTHER_EMAIL), 999, "Food", "2026-01-10")
    register(client)
    assert login(client).status_code == 303
    add(db_path, uid(db_path), 5, "Food", "2026-01-10")

    response = client.get(f"/profile?user_id={uid(db_path, OTHER_EMAIL)}")
    assert "1 expense" in response.text
    assert "₹5.00" in response.text
    assert "₹999.00" not in response.text
