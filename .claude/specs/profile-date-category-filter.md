-# Feature: Profile Date and Category Filter for Expenses

- **Feature name:** Profile date and category filter for expenses
- **Created date:** 2026-12-13
- **Last updated date:** 2026-12-13
- **Status:** Approved (decisions D1–D7 accepted at their defaults); implemented
- **Version:** 1.0

> Terminology: the app calls these records **expenses** (see `CLAUDE.md` and `.claude/specs/profile-page-design.md`). The request said "transactions"; this spec uses "expenses" to match the codebase.

---

## 1. Overview

**Feature description.** On the `/profile` page, a signed-in user can filter their expenses by a date range and by one or more categories. The page lists the matching expenses and shows the total amount for the filtered set.

**Business problem.** Once expenses are tracked (Steps 7–9), a user will have many records. The profile page is the only place that shows account-level information, so users need a way to answer "how much did I spend on food last month?" without a separate page.

**Proposed solution.** A GET form on `/profile` with a start date, an end date, and category checkboxes. The server applies the filter in SQL, scoped to the current user's id, and renders the results in the existing profile layout. No JavaScript is required.

**Expected outcome.** A user can narrow their expenses to a date range and category set, see the matching rows and total, and clear the filter to return to the full view.

**Current state (existing vs. proposed).**
- *Existing:* `/profile` renders name, email and member-since from the session user (`app.py`, `templates/profile.html`). `database/db.py` defines only `users` and `sessions`.
- *Existing:* there is **no expenses table** and no expense query anywhere in the codebase. Expense routes are placeholders (`/expenses/add`, `/expenses/{id}/edit`, `/expenses/{id}/delete`).
- *Proposed:* everything in this spec that mentions an `expenses` table or expense rows depends on that table, which Steps 7–9 would introduce. See Section 16 (dependency) and Section 17 (open questions).

---

## 2. Goals and Non-Goals

**Goals**
- Filter the signed-in user's expenses by an inclusive date range.
- Filter by one or more categories from a fixed list.
- Show the matching expenses and their total.
- Keep the filter state in the URL so a filtered view can be bookmarked or reloaded.
- Enforce per-user isolation on every query.

**Non-goals**
- Creating, editing or deleting expenses (Steps 7–9).
- Charts, category breakdowns or monthly summaries (separate feature).
- Free-text search over descriptions.
- Saving named filters or presets.
- Exporting filtered results (CSV, PDF).
- Filtering on the expense list page or dashboard, if one is built later.
- Pagination beyond a fixed row cap (see Section 4).

---

## 3. User Stories

- As a signed-in user, I want to choose a start and end date on my profile, so that I can see only the expenses from that period.
- As a signed-in user, I want to select one or more categories, so that I can see how much I spent on those categories.
- As a signed-in user, I want to see the total of the filtered expenses, so that I do not have to add up rows myself.
- As a signed-in user, I want to clear the filter, so that I can return to my full expense list.
- As a signed-in user, I want to be told when my dates are invalid, so that I know why the results did not change.

---

## 4. Functional Requirements

**Route and input**
- The filter is read from query parameters on `GET /profile`:
  - `start` — ISO date `YYYY-MM-DD`, optional.
  - `end` — ISO date `YYYY-MM-DD`, optional.
  - `category` — repeated parameter, optional, one or more values from the category allowlist.
- Missing parameters mean "no bound" on that side. No parameters means all expenses for the user.
- The route keeps `require_user` as its dependency. The user id comes only from the session, never from the query string.

**Validation rules**
- `start` and `end` must parse as real calendar dates in `YYYY-MM-DD` format.
- If `start` is after `end`, the filter is invalid.
- Each `category` value must exactly match an entry in the allowlist. Unknown values are dropped and not echoed as-is into the page.
- When the date range is invalid, the page renders with an inline error message, the expense results are **not** filtered, and the form keeps the user's input so they can correct it. The HTTP status is 200 (the profile page still works).

**Business rules**
- Date range is inclusive on both ends, compared against the expense's stored date (`YYYY-MM-DD`).
- Category filter is an OR within categories and an AND with the date range.
- The total is the sum of `amount` for all matching expenses, not only the displayed rows.
- Results are ordered by date descending, then id descending.
- At most 100 rows are displayed. If more match, the page shows "Showing the 100 most recent of N matching expenses" and the total still covers all N.

**Category allowlist (proposed, see Section 17)**
Food, Transport, Bills, Shopping, Health, Entertainment, Other. This list lives in one place in the Python code and is used for both validation and the checkboxes.

**User interactions**
- A GET form with: start date input, end date input, category checkboxes, "Apply" button, and a "Clear" link to `/profile`.
- Submitting the form reloads `/profile` with the parameters in the URL.

**Output**
- The profile card (name, email, member since) stays on the page, unchanged.
- A new "Expenses" section below it shows the total, the row count, the table of rows (date, category, description, amount), and the empty or error message where applicable.

---

## 5. Non-Functional Requirements

- **Performance:** the filter query uses an index on `(user_id, date)`. Filtering 10,000 expenses for one user should return in under 100 ms on the development machine.
- **Scalability:** the 100-row cap and server-side `SUM` keep the response size fixed regardless of how many expenses match.
- **Security:** see Section 11.
- **Accessibility:** form controls have visible labels; checkboxes are in a `<fieldset>` with a `<legend>`; the error message uses `role="alert"`; the results table has a `<caption>` that states the active filter.
- **Reliability:** an invalid filter never causes a 500 error.
- **Maintainability:** the allowlist and date parsing are defined once and reused by the route and the template. No new third-party dependencies.

---

## 6. Technical Architecture

**Proposed architecture.** Extend the existing `/profile` route rather than adding a new one. The route parses and validates the query parameters, calls one new database function, and passes the results to the template.

**Component responsibilities**
- `app.py` — read and validate query parameters; define the category allowlist; call the query function; pass results and the active filter to the template.
- `database/db.py` — one new function, `get_user_expenses(user_id, start, end, categories, limit, path=None)`, returning rows and a total. All SQL is parameterized and always includes `user_id = ?`.
- `templates/profile.html` — render the filter form, the error message, the total, the table, and the empty state.
- `static/css/style.css` — styles for the filter form and expense table, following the existing `profile-*` and `auth-*` classes.

**Data flow**

```mermaid
flowchart LR
    A[GET /profile?start&end&category] --> B{require_user}
    B -->|anonymous| C[redirect /login]
    B -->|signed in| D[parse and validate params]
    D -->|invalid dates| E[render profile with error, unfiltered results]
    D -->|valid| F[get_user_expenses user_id, filters]
    F --> G[(expenses table)]
    F --> H[rows + total + count]
    H --> I[render profile.html]
```

**Integration with existing systems**
- Reuses `require_user`, `get_current_user`, `url_for` and the `base.html` layout.
- Depends on an `expenses` table that does not exist yet (Section 7).

---

## 7. Database Design

**Prerequisite (not part of this feature):** an `expenses` table, expected to be created by Step 7. Proposed shape, which this feature needs:

```sql
CREATE TABLE IF NOT EXISTS expenses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    category    TEXT    NOT NULL,
    date        TEXT    NOT NULL,   -- 'YYYY-MM-DD'
    description TEXT    NOT NULL DEFAULT '',
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses(user_id, date);
```

**Notes**
- Money is stored as integer cents (`amount_cents`), so totals have no floating-point rounding. Decision D4 was changed from `REAL` after code review.
- `date` is a plain `YYYY-MM-DD` string. This sorts correctly and matches the date input format. No time zone handling is needed.
- `category` is stored as the allowlist text. A `CHECK` constraint or a lookup table could enforce it; the spec proposes validation in Python only, to keep the schema simple.
- No changes to the `users` or `sessions` tables.
- **Migration:** none for this feature beyond the Step 7 table. No existing records are modified.
- **Integrity:** `user_id` foreign key with `ON DELETE CASCADE` ensures expenses are removed with their user.

**Query (parameterized, user-scoped)**

```sql
SELECT id, amount_cents, category, date, description
FROM expenses
WHERE user_id = ?
  AND (? IS NULL OR date >= ?)
  AND (? IS NULL OR date <= ?)
  AND category IN (...)          -- placeholders built from the validated list only
ORDER BY date DESC, id DESC
LIMIT ?;
```

The total and count use the same `WHERE` clause with `SUM(amount_cents)` and `COUNT(*)`. If no categories are selected, the `category` clause is omitted, not left as an empty `IN ()`.

---

## 8. API Design

There is no new JSON API. The change is to one existing route.

### `GET /profile`

- **Description:** render the profile page, optionally filtered.
- **Authentication:** required. `require_user` redirects anonymous users to `/login` (existing behaviour).
- **Authorization:** the query is scoped to the session user's id. No id is accepted from the client.
- **Query parameters:**

| Name | Type | Required | Validation |
|---|---|---|---|
| `start` | string | no | `YYYY-MM-DD`, real date |
| `end` | string | no | `YYYY-MM-DD`, real date, `>= start` if both given |
| `category` | string, repeatable | no | must be in the allowlist; unknown values dropped |

- **Response:** HTML page (200) in all valid and invalid-filter cases.
- **Error responses:**
  - Invalid date or start after end: 200, page shows inline error, results unfiltered.
  - Unknown category: 200, value ignored.
  - Anonymous: 303 redirect to `/login` (existing).
- **Status codes:** 200, 303.
- **Not supported:** 400 is not used, so the profile page remains reachable with bad input.

---

## 9. Frontend Design

**Pages and components**
- `templates/profile.html` gains an "Expenses" section below the profile card.
- Filter form (`<form method="get" action="/profile">`): start date, end date, category `<fieldset>` with checkboxes, "Apply filter" button, "Clear" link.
- Error message block (shown only on invalid input).
- Summary line: "N expenses, total ₹X" (currency symbol to confirm, Section 17).
- Results table: Date, Category, Description, Amount.

**Component hierarchy**
```
profile.html
├── profile card (existing)
└── expenses section
    ├── filter form
    │   ├── date inputs (start, end)
    │   ├── category fieldset
    │   └── actions (apply, clear)
    ├── error message (conditional)
    ├── summary (count, total, active filter)
    └── expenses table | empty state
```

**State management:** none on the client. The URL query string is the single source of state. The form pre-fills from the values the route passes back, including invalid values the user typed.

**User interaction flow**
1. User opens `/profile`. Full list and total are shown.
2. User sets dates and categories, clicks "Apply filter". Page reloads with query parameters.
3. Summary and table reflect the filter.
4. "Clear" returns to `/profile` with no parameters.

**Loading states:** not needed. Server-rendered GET; the browser's own loading indicator applies.

**Error states:** invalid dates show an inline message above the results and keep the user's input in the form.

**Empty states**
- No expenses at all: "You have not added any expenses yet."
- Filter matches nothing: "No expenses match this filter. Try a wider date range or different categories."

**Responsive behaviour:** the form stacks to one column below the card width. The table scrolls horizontally on narrow screens inside a wrapper with `overflow-x: auto`.

**Accessibility**
- Every input has a `<label>`.
- Checkbox group uses `<fieldset>` and `<legend>`.
- Error message is announced (`role="alert"`).
- Table has a `<caption>` describing the active filter, and `<th scope="col">` headers.
- Focus styles are kept from the existing stylesheet.

---

## 10. Backend Design

- **Route:** extend `profile()` in `app.py`. Add a helper `_parse_expense_filter(args)` that returns `(filters, errors)`, so validation can be unit-tested without the HTTP client.
- **Service/data layer:** `get_user_expenses()` in `database/db.py`, following the existing pattern (`get_db(path)`, parameterized SQL, `conn.close()` in `finally`).
- **Middleware:** none added.
- **Background jobs:** none.
- **Caching:** none. Each request runs one query; caching would risk showing stale totals after Steps 7–9 write expenses.
- **Error handling:** validation errors are data, not exceptions. Database errors are not caught here; the app's default 500 handling applies.
- **Logging:** none added beyond existing behaviour. Do not log query values containing user data.

---

## 11. Security Considerations

- **Authentication:** unchanged; `require_user` on `/profile`.
- **Authorization:** every expense query includes `user_id = ?` with the session user's id. The route never takes a user id from the request. Per `CLAUDE.md`, expense access returns 404 for other users' records; this feature only reads the caller's own records, so no other user's expenses can appear.
- **Input validation:** dates validated with `datetime.date.fromisoformat` (or equivalent) and a length check; categories checked against the allowlist before use.
- **SQL injection:** all values bound as parameters. The `IN (...)` placeholder string is built from `len(categories)` only, never from user text.
- **Rate limiting:** none. The query is cheap and bounded (100 rows). Revisit if the app is deployed.
- **Sensitive data:** expense descriptions are personal data. They are shown only to the owner and not logged.
- **Reflected content:** the form re-renders user input through Jinja autoescaping. Do not use `|safe`.
- **Potential vulnerabilities:** a filter that accepts arbitrary category strings could become a reflected-XSS vector if rendered unescaped; the allowlist prevents this.
- **Abuse prevention:** the 100-row cap prevents large responses.

---

## 12. Edge Cases and Failure Scenarios

| Scenario | Expected behaviour |
|---|---|
| No `start`, no `end`, no categories | All expenses for the user, capped at 100 rows, total over all |
| `start` only | Expenses on or after `start` |
| `end` only | Expenses on or before `end` |
| `start` > `end` | Inline error; results unfiltered; form keeps input |
| `start` = `end` | Expenses on that single day |
| Malformed date (`2026-13-01`, `abc`) | Inline error; results unfiltered |
| Unknown category (`Hacking`) | Value dropped; other filters still apply |
| All categories unchecked | Treated as "no category filter" |
| Filter matches nothing | Empty-filter message; total shows 0 |
| User has no expenses | Empty-state message; total shows 0 |
| More than 100 matches | First 100 rows shown; count and total cover all matches |
| Very large amount | Formatted with two decimals; no overflow at realistic values |
| Duplicate query parameters (`start=…&start=…`) | Use the last value (Flask/Starlette behaviour, verify in tests) |
| Database unavailable | 500 via app default; no partial page |
| Another user's expense id or data | Not reachable; query is scoped by session user id |
| Concurrent writes while viewing | Page reflects the database at request time; no lock needed |
| Time zone | Dates are calendar dates; no time zone conversion |

**Recovery:** every invalid-input case returns the same profile page with the form populated, so the user can correct the value without re-entering everything.

---

## 13. Implementation Plan

**Phase 0 — Prerequisite (Step 7):** create the `expenses` table and index in `init_db()`, and add expense creation so the table has data to test against. Not part of this feature's scope; this spec assumes it is done.

**Phase 1 — Data layer**
- [ ] Add `get_user_expenses(user_id, start, end, categories, limit, path=None)` in `database/db.py`, returning rows, count and total.
- [ ] Ensure the query always includes `user_id = ?`.
- *Files to modify:* `database/db.py`.
- *Dependencies:* Phase 0.
- *Expected outcome:* function returns correct rows for a seeded database.

**Phase 2 — Validation and route**
- [ ] Define the category allowlist constant in `app.py`.
- [ ] Add `_parse_expense_filter(args)` returning `(filters, errors)`.
- [ ] Extend `profile()` to read filters, call the data function, and pass results, errors and the active filter to the template.
- *Files to modify:* `app.py`.
- *Dependencies:* Phase 1.
- *Expected outcome:* `/profile` returns 200 for all cases in Section 12.

**Phase 3 — Template**
- [ ] Add the filter form, error block, summary, table and empty states to `templates/profile.html`.
- [ ] Add styles for the form and table in `static/css/style.css`, reusing `profile-*` and `auth-*` classes.
- *Files to modify:* `templates/profile.html`, `static/css/style.css`.
- *Dependencies:* Phase 2.
- *Expected outcome:* filter works in the browser with no JavaScript.

**Phase 4 — Tests**
- [ ] Add tests to `tests/test_profile.py` (see Section 14).
- [ ] Update `.claude/specs/profile-page-design.md` if the profile page's described scope changes.
- *Files to create/modify:* `tests/test_profile.py`.
- *Dependencies:* Phases 1–3.

---

## 14. Testing Strategy

**Unit tests**
- `_parse_expense_filter`: valid dates; malformed dates; start after end; unknown categories dropped; empty input.
- `get_user_expenses`: date bounds inclusive; category OR; combined filters; ordering; limit; total and count across the limit.

**Integration tests (Flask/FastAPI test client, temp database, as in `tests/test_auth.py`)**
- Anonymous `GET /profile?start=…` redirects to `/login`.
- Signed-in user sees only their own expenses under any filter.
- Invalid dates return 200 with the error message and unfiltered rows.
- Unknown category does not appear in the rendered HTML.
- Filter values are re-rendered escaped (send `<script>` in `start`, assert it is not in the output).
- Empty state messages for no expenses and for no matches.
- Total equals the sum of all matching rows, including rows beyond the 100-row cap.

**Security tests**
- User A's expenses never appear in User B's filtered view, for every filter combination.
- Query-string user id (e.g. `?user_id=2`) is ignored.
- SQL-looking input in `start` and `category` is rejected or treated as data, with no error and no extra rows.

**End-to-end tests:** manual browser check in the Step 4 flow: sign in, apply each filter, clear, check error display, check mobile width.

**Performance:** optional. Seed 10,000 expenses for one user and time the query with and without the index.

**Edge case validation:** every row in Section 12 maps to at least one test above.

---

## 15. Acceptance Criteria

1. `GET /profile` with no filter parameters shows all of the signed-in user's expenses (up to 100 rows) and the correct total.
2. Setting `start` and `end` shows only expenses with dates in that inclusive range.
3. Selecting one or more categories shows only expenses in those categories.
4. Date and category filters combine with AND; categories combine with OR.
5. Invalid dates or `start` after `end` show an inline error, leave the results unfiltered, and return HTTP 200.
6. Unknown category values are ignored and never rendered.
7. A user cannot see another user's expenses under any filter combination, verified by test.
8. The total and count reflect all matching expenses, even when more than 100 rows match.
9. The empty states in Section 9 are shown when applicable.
10. The filter works with JavaScript disabled.
11. All new tests pass; existing tests in `tests/test_auth.py` and `tests/test_profile.py` still pass.
12. No new third-party dependencies are added.

---

## 16. Risks and Trade-offs

**Dependencies and sequencing (main risk).** This feature cannot be built until the `expenses` table and expense creation exist (Steps 7–9). Building it earlier would require inventing the schema here. Recommended: schedule it after Step 9, or as its own step after Step 9.

**Technical risks**
- *Money as `REAL`:** floating-point rounding in totals. Mitigation: store cents as `INTEGER` in Step 7, or round in SQL/Python before display.
- *Category list drift:** if Step 7 allows free-text categories, the allowlist will reject existing data. Mitigation: decide the category model in Step 7 before this feature.
- *Row cap hides data:** users may not notice the 100-row limit. Mitigation: explicit "Showing X of N" message.

**Architectural trade-offs**
- Extending `/profile` keeps the change small, but mixes account details with expense data on one page. A dedicated `/expenses` list would be cleaner and is the natural home for this filter once the expense list exists. Trade-off accepted here because the request names the profile page.
- Server-side filtering with GET is simple and bookmarkable, but every change reloads the page. Acceptable for this scope.
- No pagination: simpler, but a hard cap instead of navigation.

**Mitigations:** tests for isolation and validation (Section 14); single allowlist constant; parameterized queries only.

---

## 17. Assumptions and Open Questions

**Assumptions (proposed, not yet approved)**
- The feature is built after the expenses table exists.
- Categories are a fixed allowlist of seven values (Section 4), not user-defined.
- Filtering happens through query parameters on `/profile`, not a separate route.
- Date range is inclusive; no time zones.
- Currency display is ₹ (Indian rupees), with two decimals. Change if the app should use another currency.
- Invalid filters return 200 with an inline error, not 400.
- The table shows at most 100 rows.

**Decisions requiring your approval**
1. **Timing:** build this after Step 9, or as a new step? (Recommended: after Step 9, since `CLAUDE.md` says to work one step at a time and this depends on expenses.)
2. **Categories:** fixed list (as proposed), or user-defined categories? User-defined would need a `categories` table and a management UI, which is a larger feature.
3. **Filter location:** on `/profile` (as requested), or should it go on a future `/expenses` list page, with the profile page only linking to it?
4. **Money storage:** decided: integer cents.
5. **Date presets:** add "This month", "Last 30 days" shortcuts, or keep only manual dates?
6. **Pagination:** fixed 100-row cap (as proposed), or real pagination?
7. **Currency symbol:** ₹ or another symbol?

---

## 18. Definition of Done

- All functional requirements in Section 4 implemented.
- Acceptance criteria in Section 15 satisfied.
- Tests in Section 14 written and passing (`pytest`).
- Linting and type checking passing, if the project adopts them.
- Security requirements in Section 11 satisfied, including the per-user isolation test.
- `CLAUDE.md` and the profile spec updated to describe the new filter.
- No unrelated functionality broken.
