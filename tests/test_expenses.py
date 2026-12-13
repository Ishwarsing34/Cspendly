import sqlite3
from datetime import date, timedelta

import pytest

PASSWORD = "correct-horse-1"
EMAIL = "ada@example.test"
NAME = "Ada Lovelace"

VALID = {
    "amount": "250.5",
    "category": "Food",
    "date": "2026-12-10",
    "description": "Lunch",
}


def register(client, email=EMAIL, password=PASSWORD, name=NAME):
    return client.post("/register", data={"name": name, "email": email, "password": password})


def login(client, email=EMAIL, password=PASSWORD):
    return client.post("/login", data={"email": email, "password": password})


def expense_rows(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM expenses ORDER BY id").fetchall()
    conn.close()
    return rows


def user_id(db_path, email=EMAIL):
    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row[0]


@pytest.fixture
def signed_in(client, db_path):
    assert register(client).status_code == 303
    assert login(client).status_code == 303
    return client


# ---------------------------------------------------------------- access

def test_anonymous_get_add_expense_redirects_to_login(client):
    response = client.get("/expenses/add")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_anonymous_post_add_expense_redirects_and_saves_nothing(client, db_path):
    response = client.post("/expenses/add", data=VALID)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    assert expense_rows(db_path) == []


def test_signed_in_get_add_expense_shows_form_with_categories(signed_in):
    response = signed_in.get("/expenses/add")
    assert response.status_code == 200
    assert 'action="/expenses/add"' in response.text
    for category in ("Food", "Transport", "Bills", "Shopping", "Health", "Entertainment", "Other"):
        assert f'value="{category}"' in response.text
    assert response.headers["cache-control"] == "private, no-store"


# ---------------------------------------------------------------- success

def test_valid_expense_is_saved_for_the_session_user(signed_in, db_path):
    response = signed_in.post("/expenses/add", data=VALID)
    assert response.status_code == 303
    assert response.headers["location"] == "/profile"

    rows = expense_rows(db_path)
    assert len(rows) == 1
    row = rows[0]
    assert row["user_id"] == user_id(db_path)
    assert row["amount_cents"] == 25050
    assert row["category"] == "Food"
    assert row["date"] == "2026-12-10"
    assert row["description"] == "Lunch"


def test_description_is_optional(signed_in, db_path):
    data = {**VALID, "description": ""}
    assert signed_in.post("/expenses/add", data=data).status_code == 303
    assert expense_rows(db_path)[0]["description"] == ""


def test_amount_is_rounded_to_cents(signed_in, db_path):
    data = {**VALID, "amount": "10.126"}
    assert signed_in.post("/expenses/add", data=data).status_code == 303
    assert expense_rows(db_path)[0]["amount_cents"] == 1013


def test_today_is_accepted(signed_in, db_path):
    data = {**VALID, "date": date.today().isoformat()}
    assert signed_in.post("/expenses/add", data=data).status_code == 303
    assert len(expense_rows(db_path)) == 1


def test_client_supplied_user_id_is_ignored(client, db_path):
    register(client, email="other@example.test")
    register(client)
    assert login(client).status_code == 303
    data = {**VALID, "user_id": "1"}
    assert client.post("/expenses/add", data=data).status_code == 303
    rows = expense_rows(db_path)
    assert rows[0]["user_id"] == user_id(db_path, EMAIL)


# ---------------------------------------------------------------- validation

@pytest.mark.parametrize(
    "field, value, message",
    [
        ("amount", "", "Please enter an amount."),
        ("amount", "abc", "Please enter an amount."),
        ("amount", "0", "Amount must be greater than zero."),
        ("amount", "0.004", "Amount must be greater than zero."),
        ("amount", "-5", "Amount must be greater than zero."),
        ("amount", "nan", "Amount must be greater than zero."),
        ("amount", "inf", "Amount must be greater than zero."),
        ("amount", "1000001", "Amount must be 1,000,000 or less."),
        ("category", "Hacking", "Please choose a category from the list."),
        ("category", "", "Please choose a category from the list."),
        ("date", "", "Please enter a valid date."),
        ("date", "2026-13-01", "Please enter a valid date."),
        ("date", "10/12/2026", "Please enter a valid date."),
        ("description", "x" * 201, "Description must be 200 characters or fewer."),
    ],
)
def test_invalid_field_is_rejected_without_saving(signed_in, db_path, field, value, message):
    response = signed_in.post("/expenses/add", data={**VALID, field: value})
    assert response.status_code == 400
    assert message in response.text
    assert expense_rows(db_path) == []


def test_future_date_is_rejected(signed_in, db_path):
    future = (date.today() + timedelta(days=1)).isoformat()
    response = signed_in.post("/expenses/add", data={**VALID, "date": future})
    assert response.status_code == 400
    assert "The date cannot be in the future." in response.text
    assert expense_rows(db_path) == []


def test_rejected_input_is_shown_back_in_the_form(signed_in):
    response = signed_in.post("/expenses/add", data={**VALID, "amount": "-5", "description": "Taxi"})
    assert response.status_code == 400
    assert 'value="-5"' in response.text
    assert 'value="Taxi"' in response.text


def test_error_message_is_escaped(signed_in):
    response = signed_in.post(
        "/expenses/add", data={**VALID, "description": "<script>alert(1)</script>" + "x" * 200}
    )
    assert response.status_code == 400
    assert "<script>alert(1)</script>" not in response.text


def test_description_is_stripped(signed_in, db_path):
    data = {**VALID, "description": "   Lunch   "}
    assert signed_in.post("/expenses/add", data=data).status_code == 303
    assert expense_rows(db_path)[0]["description"] == "Lunch"


def test_database_constraint_failure_shows_a_form_error(signed_in, db_path, monkeypatch):
    def refuse(*args, **kwargs):
        raise sqlite3.IntegrityError("CHECK constraint failed")

    monkeypatch.setattr("app.create_expense", refuse)
    response = signed_in.post("/expenses/add", data=VALID)
    assert response.status_code == 400
    assert "That expense could not be saved." in response.text
    assert expense_rows(db_path) == []
