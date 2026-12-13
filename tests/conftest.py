import pytest
from fastapi.testclient import TestClient

import database.db as db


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
