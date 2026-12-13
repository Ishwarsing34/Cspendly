"""Helpers shared by the expense and profile filter tests."""
import re

import database.db as db

PASSWORD = "correct-horse-1"
EMAIL = "ada@example.test"
OTHER_EMAIL = "grace@example.test"


def register(client, email=EMAIL, name="Ada Lovelace"):
    return client.post("/register", data={"name": name, "email": email, "password": PASSWORD})


def login(client, email=EMAIL):
    return client.post("/login", data={"email": email, "password": PASSWORD})


def uid(db_path, email=EMAIL):
    """Id of an already registered user."""
    return db.get_user_by_email(email, path=db_path)["id"]


def new_user(db_path, email=EMAIL, name="Ada Lovelace"):
    """Insert a user directly, without a usable password, and return the id."""
    return db.create_user(name, email, "x", path=db_path)


def add(db_path, user_id, rupees, category, date_text, description=""):
    return db.create_expense(user_id, round(rupees * 100), category, date_text, description, path=db_path)


def row_dates(html):
    """Dates shown in the expense table, in page order."""
    return re.findall(r"<td>(\d{1,2} [A-Z][a-z]{2} \d{4})</td>", html)


def count_line(n):
    """The summary prefix, e.g. '1 expense,' or '4 expenses,'."""
    noun = "expense" if n == 1 else "expenses"
    return f"{n} {noun},"
