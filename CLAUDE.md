# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands (Windows)

`python3` on this machine is the Microsoft Store stub and fails — use `py` or `python`.

```powershell
py -m venv venv                                   # create venv (already done)
venv\Scripts\Activate.ps1                         # activate
python -m pip install -r requirements.txt         # fastapi, uvicorn, jinja2, python-multipart, httpx, pytest
python app.py                                     # dev server with reload, http://localhost:5001
pytest                                            # run tests (tests/test_auth.py, uses a temp DB)
pytest tests/test_file.py::test_name              # run a single test
```

## Architecture

Expense tracker built as a staged student exercise, on FastAPI (Jinja2 templates, uvicorn server).

- `app.py` — the FastAPI app: routes, `lifespan` runs `init_db()`, and a Flask-style `url_for()` template helper so templates stay unchanged. Auth helpers: `get_current_user(request)` (reads the `session` cookie) and `require_user` (dependency that redirects anonymous users to `/login`). The `current_user()` template global drives the nav. Served routes: `/`, `/register` (GET/POST), `/login` (GET/POST), `/logout`, `/terms`, `/privacy`, `/profile` (auth required).
- `auth.py` — password hashing (PBKDF2-SHA256), session token generation and SHA-256 token hashing (stdlib only).
- `templates/` — Jinja templates extending `base.html`; assets in `static/css/style.css` and `static/js/main.js`.
- `database/db.py` — `get_db()`, `init_db()` (creates `users`, `sessions` and `expenses`, with index `idx_expenses_user_date`), `create_user()`, `get_user_by_email()`, `create_expense()`, `get_user_expenses()` (filtered by date range and category, scoped to one user), and session functions `create_session()`, `get_session_user()`, `delete_session()`, `delete_expired_sessions()`. `seed_db()` is not written yet; test users come from `python -m database.seed_users [n]`. The DB file `expense_tracker.db` is gitignored.
- Sessions: server-side rows in `sessions` (token stored only as SHA-256), 7-day expiry, `HttpOnly` + `SameSite=Lax` cookie named `session`. Design and open questions: `.claude/specs/authentication-authorization.md`.

`/profile` (Step 4) is implemented: `templates/profile.html` shows name, email and member-since from the session user, with helpers `_format_member_since()` and `_initials()` in `app.py`. It also lists the user's expenses with a GET filter (start, end, categories; `_parse_expense_filter()` validates it; the category list is `EXPENSE_CATEGORIES` in `app.py`). The page has an account sidebar beside the expenses, date preset links (`_date_presets()`), and a collapsible filter; some tests match its exact markup (`.claude/specs/01-profile-ui-enhancement.md`, section 9.1). Add expense (Step 7) is implemented at `GET/POST /expenses/add` (template `expense_add.html`, validation in `_validate_expense()`). Placeholder routes in `app.py` return strings tagged with the step that implements them: edit/delete expense (Steps 8/9). Expense routes must filter by the current user's id and return 404 for other users' records. Work on one step at a time and don't implement later steps unless asked.
