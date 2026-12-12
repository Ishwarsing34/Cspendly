# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands (Windows)

`python3` on this machine is the Microsoft Store stub and fails — use `py` or `python`.

```powershell
py -m venv venv                                   # create venv (already done)
venv\Scripts\Activate.ps1                         # activate
python -m pip install -r requirements.txt         # flask, werkzeug, pytest, pytest-flask
python app.py                                     # dev server, debug on, http://localhost:5001
pytest                                            # run tests (none written yet)
pytest tests/test_file.py::test_name              # run a single test
```

## Architecture

Flask expense tracker built as a staged student exercise.

- `app.py` — the whole app: routes plus `app.run(debug=True, port=5001)`. Only `/`, `/register`, `/login` render templates so far.
- `templates/` — Jinja templates extending `base.html`; assets in `static/css/style.css` and `static/js/main.js`.
- `database/db.py` — empty stub for **Step 1**. It should provide `get_db()` (SQLite connection with `row_factory` and foreign keys enabled), `init_db()` (`CREATE TABLE IF NOT EXISTS` for all tables) and `seed_db()` (sample dev data). The DB file `expense_tracker.db` is gitignored.

Placeholder routes in `app.py` return strings tagged with the step that implements them: logout (Step 3), profile (Step 4), add/edit/delete expense (Steps 7/8/9). Work on one step at a time and don't implement later steps unless asked.
