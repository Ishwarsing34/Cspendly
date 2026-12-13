import pytest
from fastapi.testclient import TestClient

import database.db as db
from helpers import add, login, register, uid


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """Point the app at a throwaway SQLite file so tests never touch expense_tracker.db."""
    path = str(tmp_path / "test.db")
    monkeypatch.setattr(db, "DB_PATH", path)
    db.init_db(path)
    return path


@pytest.fixture
def make_client(db_path):
    """Factory for independent browser-like clients (each keeps its own cookie jar)."""
    from app import app

    def _make():
        return TestClient(app, follow_redirects=False)

    return _make


@pytest.fixture
def client(make_client):
    return make_client()


@pytest.fixture
def signed_in(client, db_path):
    assert register(client).status_code == 303
    assert login(client).status_code == 303
    return client


@pytest.fixture
def seeded(signed_in, db_path):
    """Ada's four expenses across two months and three categories: total 450."""
    me = uid(db_path)
    add(db_path, me, 100, "Food", "2026-01-05", "Lunch")
    add(db_path, me, 250, "Bills", "2026-01-15", "Electricity")
    add(db_path, me, 40, "Transport", "2026-02-01", "Bus pass")
    add(db_path, me, 60, "Food", "2026-02-10", "Groceries")
    return signed_in
