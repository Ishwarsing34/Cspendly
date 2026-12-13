# Implementation Plan: Profile Date and Category Filter

- **Source spec:** `.claude/specs/profile-date-category-filter.md` (Draft v1.0)
- **Created:** 2026-12-13
- **Status:** Implemented. Phase 0 (Step 7 add-expense) built first, then Phases 1–5. Test suite: 169 passing. Phase 6 manual browser check not yet done (see section 7).

---

## 1. Preconditions and codebase findings

Checked against the current code before planning.

| # | Finding | Impact |
|---|---|---|
| F1 | `database/db.py` defines only `users` and `sessions`. There is no `expenses` table and no expense query anywhere. | The whole feature is blocked on Step 7. Phase 0 must finish first. |
| F2 | `/profile` (`app.py`) already uses `user=Depends(require_user)` and passes name, email, member_since and initials to `profile.html`. | Phase 2 extends this function. No change to the auth dependency. |
| F3 | The profile route sets `Cache-Control: private, no-store`. | Filtered pages must keep this header, so filter results are never cached by a shared cache. |
| F4 | **Windows caveat:** `strftime("%-d")` does not work on Windows. | Any day formatting in the table uses `f"{dt.day}"`, as the profile page already does. |
| F5 | `tests/conftest.py` provides `db_path`, `make_client` and `client` fixtures with a temp database. `tests/test_profile.py` already has `register`, `login` and `signed_in` helpers. | New tests reuse these fixtures. No new test infrastructure. |
| F6 | `.btn-ghost` has no `:focus-visible` style (carried over from the profile work). | Out of scope here, but the new "Clear" link should use the same focus style as the profile sign-out. |
| F7 | Breakpoints in `style.css`: 1024, 900, 600px. Tokens: `--paper-card`, `--ink`, `--ink-muted`, `--border-soft`, `--accent`, `--radius-lg`, `--focus-ring`. | New styles use existing tokens and breakpoints only. |
| F8 | Starlette's `request.query_params.get()` returns the **last** value for a repeated key. | Spec Section 12 ("duplicate params use last value") is consistent with this. Confirm with a test rather than assume. |

---

## 2. Decisions required before Phase 1

Taken from spec Section 17. The plan assumes the drafted defaults unless changed.

| ID | Decision | Default in this plan |
|---|---|---|
| D1 | Timing | After Step 9 (requires expenses to exist) |
| D2 | Categories | Fixed allowlist: Food, Transport, Bills, Shopping, Health, Entertainment, Other |
| D3 | Filter location | `/profile` (as requested) |
| D4 | Money storage | `REAL` as in spec; **recommend integer cents** instead (see Risk R1) |
| D5 | Date presets | None; manual dates only |
| D6 | Row limit | 100 rows, with "Showing X of N" message |
| D7 | Currency | ₹, two decimals |

If D4 changes to integer cents, the `amount` column, the total formatting in Phase 3, and tests in Phase 4 change accordingly.

---

## 3. Phases

### 3.1 Phase 0: Prerequisite (Step 7 scope, not this feature)

**Gate:** nothing below starts until all items are true.

- [ ] 3.1.1 Step 7 has created the `expenses` table in `init_db()` with columns `id, user_id, amount, category, date, description, created_at`.
- [ ] 3.1.2 Index `idx_expenses_user_date ON expenses(user_id, date)` exists.
- [ ] 3.1.3 Add-expense creates rows with `category` from the D2 allowlist and `date` as `YYYY-MM-DD`.
- [ ] 3.1.4 D1–D7 are answered and this plan's defaults are confirmed or updated.

**Files:** `database/db.py` (Step 7 owns this change).
**Expected outcome:** at least one real expense row can be created through the app for testing.

---

### 3.2 Phase 1: Data layer

- [ ] 3.2.1 Add `get_user_expenses(user_id, start, end, categories, limit, path=None)` to `database/db.py`.
- [ ] 3.2.2 Return `rows` (up to `limit`), `count` and `total` from the same `WHERE` clause.
- [ ] 3.2.3 Build the `WHERE` clause with optional bounds. Omit the `category` clause entirely when `categories` is empty (never `IN ()`).
- [ ] 3.2.4 Every query includes `user_id = ?` as the first bound condition.
- [ ] 3.2.5 Follow the existing pattern: `get_db(path)`, parameterized SQL, `conn.close()` in `finally`.

**Files to modify:** `database/db.py`.
**Dependencies:** Phase 0.
**Expected outcome:** the function returns correct data against a seeded temp database.

---

### 3.3 Phase 2: Validation and route

- [ ] 3.3.1 Define `EXPENSE_CATEGORIES` (tuple of the D2 values) as one constant in `app.py`.
- [ ] 3.3.2 Add `_parse_expense_filter(args)` returning `(filters, errors)`.
  - `start` and `end`: parse with `datetime.date.fromisoformat`; reject anything that fails.
  - Reject `start > end` when both are present.
  - Keep only category values that exactly match `EXPENSE_CATEGORIES`.
- [ ] 3.3.3 Extend `profile()` to read `request.query_params` (use `getlist("category")` for categories).
- [ ] 3.3.4 On invalid dates: call the data function **unfiltered**, pass the error message, and pass the user's raw input back so the form keeps it.
- [ ] 3.3.5 Keep `Cache-Control: private, no-store` on the response (F3).
- [ ] 3.3.6 Never pass `password_hash` or any other user column to the template.

**Files to modify:** `app.py`.
**Dependencies:** Phase 1.
**Expected outcome:** `/profile` returns 200 for every row in spec Section 12.

---

### 3.4 Phase 3: Template and styles

- [ ] 3.4.1 Add an "Expenses" section below the profile card in `templates/profile.html`.
- [ ] 3.4.2 Filter form: `<form method="get" action="/profile">`, two date inputs with labels, a `<fieldset>` with `<legend>` for categories, "Apply filter" button, "Clear" link to `/profile`.
- [ ] 3.4.3 Error block with `role="alert"`, shown only on invalid input.
- [ ] 3.4.4 Summary line: "N expenses, total ₹X". Format the total with `f"{total:,.2f}"`.
- [ ] 3.4.5 Table with `<caption>` (describes active filter), `<th scope="col">` headers, columns Date, Category, Description, Amount.
- [ ] 3.4.6 Date display uses a helper that produces `13 Dec 2026` without `%-d` (F4).
- [ ] 3.4.7 Note when more than 100 rows match: "Showing the 100 most recent of N matching expenses."
- [ ] 3.4.8 Empty states: no expenses at all, and no matches for the filter (wording from spec Section 9).
- [ ] 3.4.9 Styles in `static/css/style.css`: reuse `profile-*`, `auth-*` and `btn-ghost` classes. Add `:focus-visible` to the "Clear" link using `--focus-ring`.
- [ ] 3.4.10 Table wrapper with `overflow-x: auto`; form stacks to one column at 600px.

**Files to modify:** `templates/profile.html`, `static/css/style.css`.
**Dependencies:** Phase 2.
**Expected outcome:** filter works with JavaScript disabled.

---

### 3.5 Phase 4: Tests

Add to `tests/test_profile.py`. Use existing fixtures and helpers.

**Unit tests**
- [ ] 3.5.1 `_parse_expense_filter`: valid dates; `2026-13-01`; `abc`; `start > end`; `start == end`; unknown category dropped; empty input.
- [ ] 3.5.2 `get_user_expenses`: inclusive bounds; category OR; date AND category; ordering (date desc, id desc); limit; count and total cover rows beyond the limit.

**Integration tests**
- [ ] 3.5.3 Anonymous `GET /profile?start=…` redirects to `/login`.
- [ ] 3.5.4 Signed-in user sees only their own expenses under each filter.
- [ ] 3.5.5 Invalid date returns 200, shows the error, lists unfiltered rows (AC 5).
- [ ] 3.5.6 Unknown category value does not appear in the HTML (AC 6).
- [ ] 3.5.7 `<script>` sent in `start` is escaped in the output.
- [ ] 3.5.8 Empty-state text for no expenses and for no matches (AC 9).
- [ ] 3.5.9 Total equals sum of all matches when more than 100 rows match (AC 8).
- [ ] 3.5.10 Response still has `Cache-Control: private, no-store` on a filtered request.
- [ ] 3.5.11 Duplicate `start` parameter uses the last value (F8).

**Security tests**
- [ ] 3.5.12 User A's expenses never appear in User B's filtered view, for each filter combination (AC 7).
- [ ] 3.5.13 `?user_id=<other>` is ignored.
- [ ] 3.5.14 SQL-looking text in `start` and `category` is treated as data, with no error and no extra rows.

**Dependencies:** Phases 1–3.
**Expected outcome:** all new tests pass; existing `tests/test_auth.py` and `tests/test_profile.py` tests still pass (AC 11).

---

### 3.6 Phase 5: Documentation

- [ ] 3.6.1 Update `CLAUDE.md` architecture section: the filter on `/profile`, the new `get_user_expenses()`, and remove the Step 4 placeholder note if it still applies.
- [ ] 3.6.2 Update `.claude/specs/profile-page-design.md` only if its stated scope changes (currently it says "no expense summary", which stays true for the profile card itself).
- [ ] 3.6.3 Change the spec status from Draft to Approved once D1–D7 are answered.

**Files to modify:** `CLAUDE.md`, `.claude/specs/profile-date-category-filter.md`.

---

### 3.7 Phase 6: Verification

- [ ] 3.7.1 Run `pytest`; record the pass count.
- [ ] 3.7.2 Start the dev server (`python app.py`), sign in as a seeded user with several expenses, and check each filter combination by hand.
- [ ] 3.7.3 Check invalid input and the "Clear" link.
- [ ] 3.7.4 Check the layout at a phone width (600px and below) and at desktop width.
- [ ] 3.7.5 Check that the filter works with JavaScript disabled.
- [ ] 3.7.6 Optional: time `get_user_expenses` on 10,000 seeded rows (spec Section 5 target: under 100 ms).

---

## 4. Risks

| ID | Risk | Mitigation |
|---|---|---|
| R1 | `REAL` money storage causes rounding in totals. | Store integer cents in Step 7 (D4), or round before display. |
| R2 | Step 7 allows categories outside the D2 list, so existing rows fail the allowlist. | Settle the category model in Step 7 before this feature starts. |
| R3 | Users miss that results are capped at 100 rows. | Explicit "Showing X of N" message (3.4.7). |
| R4 | Filter state on `/profile` mixes account and expense data. | Accepted per D3. A future `/expenses` page is the cleaner long-term home. |
| R5 | `expenses` table is created by Step 7 with a different shape from the spec. | Phase 0 gate checks the schema before Phase 1 starts. |

---

## 5. Out of scope for this plan

- Expense creation, editing and deletion (Steps 7–9).
- Charts, category breakdowns and monthly summaries.
- Presets, pagination and CSV export (spec Section 2 non-goals).
- The nav sign-out being hidden on phones (`style.css`, `max-width: 600px` rule). This is a separate auth-feature fix and should be tracked on its own.

---

## 6. Summary

- **Phases:** 6 (Phase 0 is a gate owned by Step 7).
- **Blocking dependency:** Step 7 expenses table, plus answers to D1–D7.
- **Files changed:** `database/db.py`, `app.py`, `templates/profile.html`, `static/css/style.css`, `tests/test_profile.py`, then docs.
- **Status:** implemented; see section 7 for what changed from the plan.

---

## 7. Implementation notes

What was built, and where it differs from the plan above.

**Phase 0 (Step 7, add expense) — done first, as chosen.**
- `database/db.py`: `expenses` table and `idx_expenses_user_date`, `create_expense()`.
- `app.py`: `GET/POST /expenses/add` with `_validate_expense()`. Edit and delete placeholders unchanged.
- `templates/expense_add.html`, tests in `tests/test_expenses.py` (25 tests).
- Validation beyond the spec: amount must be finite and between 0.01 and 1,000,000; date cannot be in the future; description max 200 characters. These are Step 7 choices, not filter requirements.

**Phases 1–3 — done.**
- Phase 1: `get_user_expenses()` returns rows (capped), count and total from one `WHERE` clause. Only the clause shape is built from code; all values are bound parameters.
- Phase 2: `EXPENSE_CATEGORIES`, `_parse_expense_filter()` returning `(filters, errors)`. Dates must match `YYYY-MM-DD` strictly; Python's `fromisoformat` would also accept `20261210`, so a regex is checked first. Invalid input drops the date filter and shows the errors.
- Phase 3: filter form, summary, table, empty states, cap note in `profile.html`.

**Deviations from the plan**
- **F7 (token names) was wrong.** The plan listed tokens such as `--paper-card` and `--ink-muted`; the stylesheet actually defines `--card`, `--muted`, `--ink-2` and `--rule`. The new styles use the real names.
- **Profile container widened** to 720px (`.profile-container`), since a four-column table does not fit the 440px auth column.
- **Tests in a separate file:** `tests/test_profile_filter.py` (not `test_profile.py`), 33 tests, to keep the profile test file manageable.
- **Category filter with only unknown values** is treated as no filter, so the full list is shown (spec Section 12).

**Phase 4 — tests:** done. See "Review follow-up" below for current counts.

**Phase 5 — docs:** `CLAUDE.md` updated; spec status set to Approved.

**Phase 6 — verification:** automated tests pass. The manual browser check (3.7.2–3.7.5) and the phone-width check have **not** been done. The plan's performance check (3.7.6) has not been run.


### Review follow-up

- **D4 changed:** money is stored as integer cents (`expenses.amount_cents`). No migration was needed; the development database had no `expenses` table.
- A date error now ignores the category filter too; the form keeps the selection.
- Users with no expenses see "0 expenses, total ₹0.00" (spec Section 12).
- Amounts are rounded to cents before validation, so `0.004` is rejected instead of causing a server error.
- `_expense_list_context()` holds the list logic; constants and the no-store header are defined once.
- Shared test helpers are in `tests/helpers.py`, fixtures in `tests/conftest.py`; five duplicate tests were removed.
- Filter tests are in `tests/test_profile_filter.py` and `tests/test_profile_date_category_filter.py`. Full suite: 169 passing.
- **Not addressed:** CSRF token on the add form, rate limiting, duplicate category values, filter values in the access log, and the nits.
