# Feature: Profile Page UI Enhancement

| | |
|---|---|
| Feature name | 01 — Profile page UI enhancement |
| Created | 2026-12-13 |
| Last updated | 2026-12-13 |
| Status | Approved |
| Version | 1.0 |

## 1. Overview

**Today (existing):** `/profile` stacks an account card above the expenses filter and table in one centred column, `.profile-container { max-width: 720px }`. The account details take the first screenful, the filter's seven checkboxes and two date inputs push the table further down, and on narrow screens the table scrolls sideways.

**Proposed:** a two-column layout (compact account sidebar, expenses as the main area), date presets, a collapsible filter with category chips, and a more readable table that becomes stacked rows on phones.

**Outcome:** a signed-in user sees their expenses without scrolling past account details and can apply a common date range in one click.

## 2. Goals and non-goals

**Goals**
- Layout redesign of `templates/profile.html`.
- Filter and table polish.
- Work without JavaScript.

**Non-goals**
- Summary stat cards, category breakdown, charts.
- Entrance animations or other new motion.
- Edit or delete expense (Steps 8 and 9), pagination, sorting.
- Database, schema or dependency changes.
- Restyling other pages.

## 3. User stories

- As a signed-in user, I want my expenses to be the main content of the page, so that I can check them quickly.
- As a signed-in user, I want one-click date ranges, so that I do not have to fill in two date fields.
- As a signed-in user, I want the filter out of the way until I need it, so that the table is visible.
- As a phone user, I want each expense to fit the screen, so that I do not scroll sideways.

## 4. Functional requirements

### 4.1 Layout
- Page header "Your profile" spans both columns.
- Sidebar: avatar, name, email, member-since, Sign out.
- Main: title with "Add expense", presets, filter, errors, summary line, table or empty state.

### 4.2 Date presets
| Label | start | end |
|---|---|---|
| All time | — | — |
| This month | first day of the current month | today |
| Last 30 days | today − 29 days | today |
| This year | 1 January of the current year | today |

- Presets are plain links to `/profile?...`.
- A preset keeps the valid selected categories and replaces both dates.
- The preset whose dates equal the applied dates is marked `aria-current="true"`. "All time" is marked when no dates are applied. Custom dates, or filter errors, mark none.

### 4.3 Collapsible filter
- Native `<details>` / `<summary>` around the existing form.
- Open when a filter is active or there are filter errors; otherwise closed.
- Summary text is "Filter", followed by the number of active criteria when any (a date range counts as one, each category as one).
- "Apply filter" and "Clear" keep their current behaviour.

### 4.4 Category chips
- The existing checkboxes, styled as pill chips. The checkbox stays a real, focusable input, and the checked state is shown by more than colour (check mark or the native box).

### 4.5 Table
- Category shown as a badge (text always present).
- Row hover highlight, tabular figures for amounts.
- At 600px and below, each row is a stacked block: description and amount first, category and date beneath. No horizontal scrolling.
- Summary line (count, total, filter label), the 100-row cap note and both empty states keep their current text.

## 5. Non-functional requirements

- **Performance:** no new queries, libraries or image assets.
- **Accessibility:** keyboard operable, visible focus (`--focus`), WCAG AA contrast, touch targets of at least 40px for chips and presets.
- **Maintainability:** reuse the existing CSS variables; new classes are profile-specific so login and register are unaffected.
- **Compatibility:** no inline styles or `on*=` handlers.

## 6. Technical approach

| Option | For | Against |
|---|---|---|
| **A. Server-rendered HTML + CSS (selected)** | Matches the project, works without JS, testable with the existing test client | Preset clicks reload the page |
| B. JavaScript filtering in the browser | No reloads | Only the 100 loaded rows could be filtered, so totals would be wrong; duplicates server validation |
| C. CSS framework | Ready-made components | New dependency, clashes with the current design |

A is selected. `main.js` needs no change.

```mermaid
flowchart LR
    Q[GET /profile query] --> P[_parse_expense_filter]
    P --> L[_expense_list_context]
    L --> DB[get_user_expenses, scoped to user id]
    P --> S[_date_presets - new]
    L --> T[profile.html]
    S --> T
```

## 7. Database design

No changes.

## 8. API design

No new endpoints. `GET /profile` keeps its parameters (`start`, `end`, `category`), validation, authentication (`require_user`, redirect to `/login`), status codes and `Cache-Control: private, no-store`.

## 9. Frontend design

```
auth-section (profile variant, content top-aligned)
└── profile-container            max-width var(--max)
    ├── auth-header              spans both columns
    ├── aside.auth-card          avatar, dl, sign out   (~300px, sticky)
    └── section.expenses-card
        ├── expenses-header      title, Add expense
        ├── nav.date-presets     aria-label="Date range"
        ├── details.filter-panel
        │   └── form.filter-form
        ├── filter errors        role="alert"
        ├── expense-summary
        └── table or empty state
```

**Responsive**
- Above 900px: two columns; main column is `minmax(0, 1fr)`. The sidebar is sticky below the navbar (`top: calc(var(--nav-h) + 1.5rem)`).
- 900px and below: one column, sidebar not sticky. The account card stays above the expenses (source order is unchanged) but is compact, with the avatar beside the details.
- 600px and below: stacked table rows; `thead` visually hidden, not `display: none`.

**States:** errors, "no matches" and "no expenses yet" as today. There is no client-side loading state.

### 9.1 Markup that existing tests depend on

These must stay exactly as they are:
- `<td>` for date and description has **no attributes** (`tests/helpers.py`, and `<td>—</td>`). Use `nth-child` selectors for the mobile layout, not `data-label`.
- `<caption>`, `<th scope="col">…</th>`, `<th scope="col" class="num">Amount</th>`.
- Exactly three `<dt>` elements, inside a `<dl`; `class="profile-unknown"`; `class="btn-ghost profile-signout"`.
- The filter form is the first `<form>`, starting `<form method="get" action="/profile"`.
- `<fieldset …>` immediately followed by `<legend>Categories</legend>`.
- Each checkbox keeps `value="…"` directly followed by `checked`.
- `href="/profile">Clear</a>`.

## 10. Backend design

One addition in `app.py`:

- `_date_presets(today, filters, errors)` returns a list of `{label, url, active}`. It is pure (`today` is passed in), builds query strings with `urllib.parse.urlencode`, and uses only categories already checked against `EXPENSE_CATEGORIES`.
- `profile()` adds `date_presets` and the active-criteria count to the template context.

"Today" is `date.today()` (server local time), the same as the add-expense validation.

## 11. Security considerations

- Authentication and per-user scoping are unchanged.
- Jinja autoescaping stays on; no `|safe`.
- Preset URLs are built from computed dates and allow-listed categories, never from the raw `start` / `end` text.
- No personal data other than what the page already shows.

## 12. Edge cases

- Invalid or reversed dates: error shown, filter panel open, no preset active, unfiltered results.
- Unknown category in the query: ignored, and not copied into preset links.
- First day of a month or year: the preset's start equals its end.
- Two presets can have identical ranges (for example on 1 January, "This month" and "This year"); mark only the first.
- Long name, email or description: wraps without widening either column.
- Large amounts such as ₹1,234,567.50: do not wrap or overlap on a 320px screen.
- Zero expenses: the layout holds with a short main column.

## 13. Implementation plan

**Phase 1 — Layout**
- [ ] Restructure `templates/profile.html` into sidebar and main.
- [ ] Add the grid and breakpoints in `static/css/style.css`.

**Phase 2 — Presets and filter** (depends on phase 1)
- [ ] Add `_date_presets()` in `app.py` and pass it to the template.
- [ ] Add the preset links, `<details>` wrapper and chip styles.

**Phase 3 — Table** (depends on phase 1)
- [ ] Add category badges, row styles and the mobile stacked layout.

**Phase 4 — Verify**
- [ ] Add `tests/test_profile_ui.py`.
- [ ] Run `pytest`.
- [ ] Check in a browser at 1280px, 768px and 375px, by keyboard, and with JavaScript off.
- [ ] Update `CLAUDE.md`.

## 14. Testing strategy

- **Unit:** `_date_presets()` for mid-month, first of month, 1 January, leap day, active marking, category preservation, errors.
- **Integration:** preset links present and correctly scoped; filter panel `open` only when required; count in the summary.
- **Regression:** the whole existing suite passes unchanged.
- **Security:** hostile `category` and `start` values never appear unescaped in preset links; another user's data never appears.
- **Manual:** responsive layout, keyboard order, focus visibility.

## 15. Acceptance criteria

- [ ] At 1280px the account sidebar and expenses sit side by side, and the first table rows are visible without scrolling.
- [ ] At 375px there is no horizontal page or table scrolling.
- [ ] Each of the four presets applies the range in 4.2 and keeps selected categories.
- [ ] The filter panel is closed on a plain visit and open when filtered or invalid.
- [ ] Filtering, presets and the panel work with JavaScript disabled.
- [ ] Login and register pages look unchanged.
- [ ] All tests pass without editing existing ones.

## 16. Risks and trade-offs

- **Table semantics on mobile:** changing `display` on table elements can make some screen readers drop table semantics. Because the tests require bare `<td>` elements, ARIA cell roles cannot be added. Mitigation: each value is understandable without its header; test with a screen reader if this matters.
- **Shared classes:** `.auth-section` and `.auth-card` are used by login and register. Override only through profile-specific selectors.
- **Extra click:** a closed filter panel adds a step for custom ranges. Presets offset this.
- **Uncommitted base:** the filter and add-expense work this builds on is not committed yet. Commit it first so this change can be reviewed separately.

## 17. Assumptions and open questions

**Assumptions**
- Date presets are part of "filter polish".
- The current visual identity (colours, fonts) stays.

**Open questions**
1. Are the four presets the right set, or should "Last month" be included?
2. On phones, is it acceptable for the compact account card to stay above the expenses?

## 18. Definition of done

- Functional requirements and acceptance criteria met.
- `pytest` passes (the project has no configured linter or type checker).
- `CLAUDE.md` updated.
- No unrelated behaviour changed.
