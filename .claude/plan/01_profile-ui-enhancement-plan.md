# Implementation Plan: Profile Page UI Enhancement

- **Source spec:** `.claude/specs/01-profile-ui-enhancement.md` (Draft v1.0)
- **Created:** 2026-12-13
- **Status:** Implemented; 189 tests passing. Layout checked with headless Edge screenshots (1280, 768, 375, 320px). Keyboard, screen-reader and live-browser checks not done.
- **Baseline:** `pytest` — 169 passed, 1 deprecation warning (from `fastapi.testclient`)

## 1. Findings from the code

| # | Finding | Effect on the plan |
|---|---|---|
| F1 | `.auth-section` is a flex box with `align-items: center`; `.auth-container` is capped at 440px; both are shared with login and register. | Override with profile-only classes (`.profile-section`, `.profile-container`). |
| F2 | `.navbar` is already `position: sticky`, and `--nav-h` exists. | The sidebar can stick at `calc(var(--nav-h) + 1.5rem)`. |
| F3 | `_parse_expense_filter()` keeps duplicate category values. | Deduplicate with `dict.fromkeys` for the filter count and preset links, so `?category=Food&category=Food` counts once. |
| F4 | With filter errors, `start_date` and `end_date` are `None` but `filters["categories"]` is still filled. | Presets and the count must check `errors` first. |
| F5 | Tests match exact markup (spec 9.1), and `count_line()` expects `"N expense(s),"` on one line. | Do not reformat the summary line, `<td>`s, form tag or checkboxes. |

## 2. Assumed answers to the spec's open questions

- **D1:** four presets; no "Last month".
- **D2:** on phones the compact account card stays above the expenses.

## 3. Before starting

- [ ] Commit the current uncommitted filter and add-expense work (only when you ask), so this change has its own diff.

## 4. Phases

### Phase 1 — Logic and its tests (`app.py`, `tests/test_profile_ui.py`)

- [ ] `_date_presets(today, filters, errors)` next to the other expense helpers. Returns four `{label, url, active}` dicts.
  - Ranges: none; `today.replace(day=1)`; `today - timedelta(days=29)`; `today.replace(month=1, day=1)`; all end at `today` except "All time".
  - URL: `/profile`, plus `urlencode` of `start`, `end` and one `category` per selected value. No `?` when there is nothing to add.
  - Active: none if `errors`; otherwise the **first** preset whose dates equal `filters["start_date"]` and `filters["end_date"]`.
- [ ] `_active_filter_count(filters, errors)`: 0 on errors; otherwise 1 for any date plus the number of distinct categories.
- [ ] Unit tests: mid-month, first of month, 1 January, 29 February, custom range, only one date, errors, category preservation and dedup.

**Done when:** unit tests pass. Nothing visible changes yet.

### Phase 2 — Layout (`templates/profile.html`, `static/css/style.css`)

- [ ] Add `profile-section` to the section; wrap header, sidebar and main in a grid inside `.profile-container`.
- [ ] Change the account `div.auth-card` to `<aside class="auth-card profile-sidebar" aria-label="Account">`, contents unchanged.
- [ ] Grid: `300px minmax(0, 1fr)`, `align-items: start`, header on `grid-column: 1 / -1`, max width `var(--max)`.
- [ ] Sticky sidebar above 900px; one column at 900px and below, with the avatar beside the details.

**Done when:** columns are side by side on desktop, stacked on narrow screens, and login/register look the same.

### Phase 3 — Presets and filter

- [ ] `_expense_list_context()` also returns `date_presets`, `filter_count` and `filter_open` (`filter_active or bool(errors)`). This keeps `profile()` unchanged.
- [ ] Template: `<nav class="date-presets" aria-label="Date range">` with `aria-current="true"` on the active link.
- [ ] Wrap the form in `<details class="filter-panel">`, adding `open` when `filter_open`. Summary: "Filter" or "Filter (N)".
- [ ] CSS: preset pills and category chips, at least 40px high. Keep the native checkbox visible; `:has(input:checked)` adds the highlight only as an extra cue.

**Done when:** presets filter correctly and the panel opens only when filtered or invalid.

### Phase 4 — Table

- [ ] Wrap the category in `<span class="category-badge">`. Leave the `<td>` tags bare.
- [ ] Row hover, `font-variant-numeric: tabular-nums` on amounts.
- [ ] At 600px and below: each `tr` is a two-column grid placed with `nth-child` (description and amount on the first line, category and date on the second); `thead` visually hidden; caption stays.

**Done when:** no horizontal scrolling at 375px.

### Phase 5 — Verify and document

- [ ] Integration tests in `tests/test_profile_ui.py`: preset hrefs, `aria-current`, panel `open` state, filter count, hostile `start`/`category` not reflected in preset links, anonymous redirect.
- [ ] `pytest`: all 169 existing tests pass **unedited**, plus the new ones.
- [ ] Browser check with a seeded user (`python -m database.seed_users`, then add expenses) at 1280, 768, 375 and 320px; keyboard only; JavaScript off; login and register unchanged.
- [ ] Update `CLAUDE.md` (presets and new layout) and set the spec status to Approved.

## 5. Order and dependencies

Phase 1 is independent. Phase 2 comes before 3 and 4, which do not depend on each other. Phase 5 is last.

## 6. Risks

| Risk | Mitigation |
|---|---|
| A template edit breaks an exact-markup test. | Run `pytest` after each of phases 2, 3 and 4. |
| Profile CSS leaks into login or register. | Use only `.profile-*` and new class names. |
| Stacked rows lose table semantics in some screen readers. | Accepted in spec section 16; check during phase 5 if a screen reader is available. |

## 7. Out of scope

Stat cards, charts, animations, edit/delete expense, sorting, pagination, schema or dependency changes, `main.js`.
