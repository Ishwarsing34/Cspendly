# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands (Windows)

`python3` on this machine is the Microsoft Store stub and fails — use `py` or `python`.

```powershell
py -m venv venv                                   # create venv (already done)
venv\Scripts\Activate.ps1                         # activate
python -m pip install -r requirements.txt         # fastapi, uvicorn, jinja2, python-multipart, httpx, pytest
python app.py                                     # dev server with reload, http://localhost:5001
pytest                                            # run tests (none written yet)
pytest tests/test_file.py::test_name              # run a single test
```

## Architecture

Expense tracker built as a staged student exercise, on FastAPI (Jinja2 templates, uvicorn server).

- `app.py` — the FastAPI app: routes, `lifespan` runs `init_db()`, and a Flask-style `url_for()` template helper so templates stay unchanged. Served routes: `/`, `/register` (GET/POST), `/login` (GET/POST), `/terms`, `/privacy`.
- `auth.py` — password hashing (PBKDF2-SHA256, stdlib only).
- `templates/` — Jinja templates extending `base.html`; assets in `static/css/style.css` and `static/js/main.js`.
- `database/db.py` — `get_db()`, `init_db()` (currently creates only the `users` table), `create_user()`, `get_user_by_email()`. `seed_db()` is not written yet. The DB file `expense_tracker.db` is gitignored.

Placeholder routes in `app.py` return strings tagged with the step that implements them: logout (Step 3), profile (Step 4), add/edit/delete expense (Steps 7/8/9). Work on one step at a time and don't implement later steps unless asked.
