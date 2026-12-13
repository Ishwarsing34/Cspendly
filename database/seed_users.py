"""Seed the development database with synthetic test users.

Usage (from the project root):
    python -m database.seed_users [number-of-users]

Defaults to 10 users. Emails use the reserved .example domain, so no real
addresses are created. Existing emails are skipped, never overwritten.
"""

import sqlite3
import sys

from auth import hash_password
from database.db import DB_PATH, get_db, init_db

DEV_PASSWORD = "Password123!"
DEFAULT_COUNT = 10

FIRST_NAMES = [
    "Aarav", "Diya", "Rohan", "Meera", "Kabir", "Ananya", "Vikram", "Isha",
    "Arjun", "Neha", "Siddharth", "Kavya", "Rahul", "Priya", "Nikhil", "Sneha",
]
LAST_NAMES = [
    "Sharma", "Patel", "Singh", "Iyer", "Reddy", "Gupta", "Mehta", "Nair",
    "Kapoor", "Das", "Joshi", "Verma", "Rao", "Malhotra", "Chopra", "Bose",
]


def build_users(count):
    """Return (name, email) pairs with unique, synthetic values."""
    users = []
    for i in range(count):
        first = FIRST_NAMES[i % len(FIRST_NAMES)]
        last = LAST_NAMES[(i * 7) % len(LAST_NAMES)]
        email = f"dev.user{i + 1}@example.test"
        users.append((f"{first} {last}", email))
    return users


def seed(count=DEFAULT_COUNT, path=None):
    init_db(path)
    users = build_users(count)
    password_hash = hash_password(DEV_PASSWORD)  # hash once, reuse for all dev users

    conn = get_db(path)
    created, skipped, failed = 0, 0, 0
    try:
        for name, email in users:
            try:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, password_hash),
                )
                if cur.rowcount == 1:
                    created += 1
                else:
                    skipped += 1  # email already exists
            except sqlite3.Error as exc:
                failed += 1
                print(f"FAILED {email}: {exc}")
        conn.commit()
        total = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    except sqlite3.Error as exc:
        conn.rollback()
        raise SystemExit(f"Seeding aborted, nothing committed: {exc}")
    finally:
        conn.close()

    print(f"Database: {path or DB_PATH}")
    print(f"Requested: {count}  Created: {created}  Skipped (existing): {skipped}  Failed: {failed}")
    print(f"Total users in database: {total}")
    return created, skipped, failed


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_COUNT
    if n < 1:
        raise SystemExit("Number of users must be at least 1.")
    seed(n)
