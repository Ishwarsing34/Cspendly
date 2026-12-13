import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "expense_tracker.db")


def get_db(path=None):
    """Return a SQLite connection with row access by column name and foreign keys on."""
    conn = sqlite3.connect(path or DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=None):
    """Create tables if they do not already exist."""
    conn = get_db(path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT    NOT NULL,
                email         TEXT    NOT NULL UNIQUE,
                password_hash TEXT    NOT NULL,
                created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash  TEXT    NOT NULL UNIQUE,
                created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
                expires_at  TEXT    NOT NULL
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id)")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                category    TEXT    NOT NULL,
                date        TEXT    NOT NULL,
                description TEXT    NOT NULL DEFAULT '',
                created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses(user_id, date)"
        )
        conn.commit()
    finally:
        conn.close()


def create_user(name, email, password_hash, path=None):
    """Insert a user and return its id. Raises sqlite3.IntegrityError if the email is taken."""
    conn = get_db(path)
    try:
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, password_hash),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_user_by_email(email, path=None):
    """Return the user row for this email, or None."""
    conn = get_db(path)
    try:
        return conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    finally:
        conn.close()


def create_expense(user_id, amount_cents, category, date, description, path=None):
    """Insert an expense for this user and return its id. Callers must validate the inputs first."""
    conn = get_db(path)
    try:
        cur = conn.execute(
            """
            INSERT INTO expenses (user_id, amount_cents, category, date, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, amount_cents, category, date, description),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_user_expenses(user_id, start=None, end=None, categories=None, limit=100, path=None):
    """Return the user's matching expenses, newest first, plus the count and total of all matches.

    start and end are inclusive 'YYYY-MM-DD' strings or None. categories is a list or None.
    Only the SQL clause shape is built from code; every user-supplied value is a bound parameter.
    """
    clauses = ["user_id = ?"]
    params = [user_id]
    if start is not None:
        clauses.append("date >= ?")
        params.append(start)
    if end is not None:
        clauses.append("date <= ?")
        params.append(end)
    if categories:
        clauses.append("category IN ({})".format(",".join("?" * len(categories))))
        params.extend(categories)
    where = " AND ".join(clauses)

    conn = get_db(path)
    try:
        summary = conn.execute(
            f"SELECT COUNT(*) AS count, COALESCE(SUM(amount_cents), 0) AS total_cents FROM expenses WHERE {where}",
            params,
        ).fetchone()
        rows = conn.execute(
            f"""
            SELECT id, amount_cents, category, date, description
            FROM expenses
            WHERE {where}
            ORDER BY date DESC, id DESC
            LIMIT ?
            """,
            [*params, limit],
        ).fetchall()
        return {"rows": rows, "count": summary["count"], "total_cents": summary["total_cents"]}
    finally:
        conn.close()


def create_session(user_id, token_hash, expires_at, path=None):
    """Store a session. expires_at is a 'YYYY-MM-DD HH:MM:SS' UTC string."""
    conn = get_db(path)
    try:
        conn.execute(
            "INSERT INTO sessions (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
            (user_id, token_hash, expires_at),
        )
        conn.commit()
    finally:
        conn.close()


def get_session_user(token_hash, now, path=None):
    """Return the user row owning an unexpired session, or None. now is a UTC 'YYYY-MM-DD HH:MM:SS' string."""
    conn = get_db(path)
    try:
        return conn.execute(
            """
            SELECT users.* FROM sessions
            JOIN users ON users.id = sessions.user_id
            WHERE sessions.token_hash = ? AND sessions.expires_at > ?
            """,
            (token_hash, now),
        ).fetchone()
    finally:
        conn.close()


def delete_session(token_hash, path=None):
    """Delete the session with this token hash, if it exists."""
    conn = get_db(path)
    try:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
        conn.commit()
    finally:
        conn.close()


def delete_expired_sessions(now, path=None):
    """Remove sessions that have expired. Returns the number of rows deleted."""
    conn = get_db(path)
    try:
        cur = conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()
