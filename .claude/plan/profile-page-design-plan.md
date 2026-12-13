# Implementation Plan: Profile Page Design

- **Source spec:** `.claude/specs/profile-page-design.md` (Draft v1.0)
- **Created:** 2026-12-13
- **Status:** Implemented. Phases 1–5 done; 43 tests pass. Decisions taken: Phase 3 included, D1 avatar kept, D2 date shown only in the detail list, spec open questions answered with the drafted defaults.

---

## 0. Preconditions and findings from the codebase

Checked before planning. These affect the work:

| # | Finding | Impact |
|---|---|---|
| F1 | `/profile` is currently `dependencies=[Depends(require_user)]` returning plain text. | Phase 1 changes the decorator to a parameter (`user=Depends(require_user)`) so the row is available to the template. |
| F2 | `created_at` is stored as UTC text `YYYY-MM-DD HH:MM:SS`. | Date formatting uses `strptime`. |
| F3 | **Windows caveat:** `strftime("%-d")` is not supported on Windows. The app runs on Windows 11. | Day is formatted with `f"{dt.day}"`, not `%-d`. Month and year use `%B %Y`. |
| F4 | `.btn-ghost` (the spec's sign-out control) has **no `:focus-visible` style**. The focus token `--focus-ring` exists but is unused by it. | Phase 2 adds a focus style for the sign-out control. |
| F5 | **Existing mobile bug from the auth work:** at `max-width: 600px`, `style.css` line 901 hides every `.nav-links a` except `.nav-cta`. The nav "Sign out" link is therefore hidden on phones, and a signed-in phone user has no nav sign-out. | Phase 3 fixes this. It is outside the profile spec, but it is a regression in the auth feature I implemented. Needs approval (Section 7). |
| F6 | The repo has no `frontend-design` skill in this session's skill list. | The design in Section 2 is derived from the project's own tokens and components in `style.css`, not from that skill. Tell me if you want it re-run once the skill is available. |
| F7 | Existing tokens: `--paper-card`, `--paper`, `--ink`, `--ink-muted`, `--ink-faint`, `--border-soft`, `--accent`, `--accent-light`, `--accent-2`, `--radius-lg`, `--shadow-md`, `--font-display`, `--focus-ring`. Breakpoints used: 1024px, 900px, 600px. | All new styles use these tokens. No new colours. |

---

## 1. Design

### 1.1 Design intent
A calm, single-purpose account card. The page should feel like the rest of Spendly: warm paper background, a serif heading, one white card with a soft shadow, and generous whitespace. Nothing here is decorative beyond the card.

### 1.2 Page structure

```
┌──────────────────────────── navbar ────────────────────────────┐
│                                                                 │
│                       Your profile          (DM Serif, 2.4rem)  │
│               Your account details          (muted subtitle)     │
│                                                                 │
│   ┌────────────────── auth-card ──────────────────────────┐     │
│   │   (AR)   Aarav Sharma                                 │     │
│   │          Member since 13 December 2026                │     │
│   │   ───────────────────────────────────────────────     │     │
│   │   FULL NAME        Aarav Sharma                       │     │
│   │   ───────────────────────────────────────────────     │     │
│   │   EMAIL ADDRESS    dev.user1@example.test             │     │
│   │   ───────────────────────────────────────────────     │     │
│   │   MEMBER SINCE     13 December 2026                   │     │
│   │   ───────────────────────────────────────────────     │     │
│   │                                  [ Sign out ]         │     │
│   └───────────────────────────────────────────────────────┘     │
│                                                                 │
└──────────────────────────── footer ────────────────────────────┘
```

- Reuses `section.auth-section` → `div.auth-container` (max width `--auth-width`, 440px) → `div.auth-header` → `div.auth-card`. Same vertical rhythm and centring as the sign-in and register pages.
- The header has the title and subtitle only, centred, as on the auth pages.

### 1.3 Visual details

**Avatar (optional, see Open Question D1):** a 56px circle at the top of the card, showing the user's initials on `--accent-light` with `--accent` text in `--font-display`. The initials come from the first letter of the first and last name words (single-word names use one letter). A name with no letters falls back to `?`. This adds no data and no request.

**Name and member-since block (top of card):**
- Name: `--font-display`, 1.5rem, `--ink`.
- "Member since …": 0.9rem, `--ink-muted`, beneath the name.
- Shown twice on purpose: once as the identity block, once in the detail list. The detail list is the authoritative, labelled version. If this reads as duplicate, drop the one in the identity block (Open Question D2).

**Detail list (`<dl>`):**
- Each row is a two-column grid: label column ~9rem, value column flexible.
- Row separator: 1px `--border-soft` between rows, none after the last row.
- Label (`dt`): 0.8rem, uppercase, letter-spacing 0.06em, `--ink-muted`, weight 500.
- Value (`dd`): 1rem, `--ink`, weight 400, `overflow-wrap: anywhere` so long emails and names wrap instead of overflowing.
- Vertical padding per row: 0.9rem.

**Unknown value:** "Unknown" in `--ink-faint`, italic. It must be visibly different from real data but still readable.

**Sign-out control:**
- `a.btn-ghost.profile-signout`, full width, 50px tall, placed after a `--border-soft` top rule with 1.75rem top margin.
- Label: "Sign out".
- Hover uses the existing `.btn-ghost:hover`.
- Focus: `box-shadow: var(--focus-ring); outline: none;` (fixes F4).
- No danger colour: sign-out is not destructive.

### 1.4 States

| State | Behaviour |
|---|---|
| Normal | As above. |
| Missing or malformed `created_at` | "Unknown" in the member-since fields. Page remains `200`. |
| Very long name or email | Wraps inside the value column. No horizontal scroll at 320px wide. |
| Name with HTML | Shown as escaped text (Jinja autoescape). |
| Anonymous | Redirect to `/login`. No page is rendered. |
| Server error | Standard `500`. No partial page. |

No loading spinner, skeleton, or empty-state illustration: the page is server-rendered and has no empty collection.

### 1.5 Responsive behaviour

| Width | Layout |
|---|---|
| > 600px | Card padding `2.5rem 2.25rem`. Detail rows use two columns (label ~9rem, value flexible). |
| ≤ 600px | `.auth-section` padding `2.5rem 1.25rem 3.5rem` (existing). Card padding `2rem 1.5rem` (existing). Detail rows stack: label above value, 0.35rem gap. Sign-out stays full width. |
| 320px minimum | No horizontal overflow. The nav brand and the signed-in name must not overlap (see F5 for the nav). |

### 1.6 Accessibility

- Semantic structure: one `h1` ("Your profile"), `dl` for the fields, a real `a` for sign-out with visible text.
- Contrast: `--ink` on `--paper-card` and `--ink-muted` on `--paper-card` both exceed WCAG AA for their sizes. `--ink-faint` is used only for the "Unknown" placeholder (decorative placeholder text, still legible at 1rem italic). If the audit disagrees, switch "Unknown" to `--ink-muted`.
- Focus: visible ring on the sign-out control (`--focus-ring`, 3px amber, matches the existing focus language).
- Motion: the existing `prefers-reduced-motion` block already disables transitions. The profile page adds no animation.
- Screen readers: the avatar initials are `aria-hidden="true"`, because the name directly below says the same thing.

### 1.7 Copy

- Title: "Your profile"
- Subtitle: "Your account details"
- Labels: "Full name", "Email address", "Member since"
- Button: "Sign out"
- Unknown: "Unknown"

---

## 2. Design tokens and CSS to add

All values come from existing tokens. The only new selectors are:

```css
/* Profile page (append to Forms & auth section of static/css/style.css) */

.profile-avatar {
    width: 56px;
    height: 56px;
    border-radius: 50%;
    background: var(--accent-light);
    color: var(--accent);
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: var(--font-display);
    font-size: 1.35rem;
    margin-bottom: 1rem;
}

.profile-identity-name {
    font-family: var(--font-display);
    font-size: 1.5rem;
    line-height: 1.2;
    color: var(--ink);
    overflow-wrap: anywhere;
}

.profile-identity-since {
    font-size: 0.9rem;
    color: var(--ink-muted);
    margin-top: 0.25rem;
}

.profile-identity {
    padding-bottom: 1.75rem;
    margin-bottom: 0.25rem;
    border-bottom: 1px solid var(--border-soft);
}

.profile-details { margin: 0; }

.profile-row {
    display: grid;
    grid-template-columns: 9rem 1fr;
    gap: 1rem;
    align-items: baseline;
    padding: 0.9rem 0;
    border-bottom: 1px solid var(--border-soft);
}

.profile-row:last-child { border-bottom: none; }

.profile-row dt {
    font-size: 0.8rem;
    font-weight: 500;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--ink-muted);
}

.profile-row dd {
    margin: 0;
    font-size: 1rem;
    color: var(--ink);
    overflow-wrap: anywhere;
}

.profile-unknown {
    color: var(--ink-faint);
    font-style: italic;
}

.profile-signout {
    width: 100%;
    margin-top: 1.75rem;
}

.profile-signout:focus-visible {
    outline: none;
    box-shadow: var(--focus-ring);
}

/* inside the existing @media (max-width: 600px) block */
.profile-row {
    grid-template-columns: 1fr;
    gap: 0.35rem;
}
```

Notes:
- `text-transform: uppercase` affects display only; the `dt` text stays "Full name" in the HTML and in tests.
- The mobile rule goes inside the existing `@media (max-width: 600px)` block, not a new block.

---

## 3. Implementation phases

### Phase 1 — Route, helpers and template

**Goal:** `/profile` renders the signed-in user's details. Anonymous behaviour unchanged.

- [ ] In `app.py`, add `_format_member_since(created_at: str) -> str`:
  - Parse with `datetime.strptime(created_at, "%Y-%m-%d %H:%M:%S")`.
  - Return `f"{dt.day} {dt.strftime('%B %Y')}"` (Windows-safe, see F3).
  - Return `"Unknown"` on `ValueError` or `TypeError`.
- [ ] In `app.py`, add `_initials(name: str) -> str`:
  - Split on whitespace; use first letter of first word and of last word when there are two or more words; otherwise the first letter of the single word.
  - Uppercase. Return `"?"` when no letters.
- [ ] In `app.py`, replace the `/profile` placeholder:
  - Signature: `def profile(request: Request, user=Depends(require_user))`.
  - Remove `dependencies=[Depends(require_user)]` from the decorator.
  - Build context: `name`, `email`, `member_since`, `initials`.
  - Return `templates.TemplateResponse(request, "profile.html", context, headers={"Cache-Control": "private, no-store"})`.
  - Do **not** pass the row or `password_hash` into the template.
- [ ] Create `templates/profile.html`:
  - `{% extends "base.html" %}`, `{% block title %}Your profile — Spendly{% endblock %}`.
  - Structure from Section 1.2 and component tree from the spec (9.2).
  - `dl.profile-details` with three `div.profile-row` items, each `dt` + `dd`.
  - `member_since == "Unknown"` renders with `class="profile-unknown"`.
  - Sign-out: `<a class="btn-ghost profile-signout" href="{{ url_for('logout') }}">Sign out</a>`.
  - Avatar `div` with `aria-hidden="true"`.

**Files to modify:** `app.py`
**Files to create:** `templates/profile.html`
**Dependencies:** none (auth feature implemented)
**Expected outcome:** signed-in `GET /profile` → `200` with the three fields; anonymous → `303 /login`.

**Verify:** run the dev server and open `/profile` as `dev.user1@example.test` (seeded, password `Password123!`).

### Phase 2 — Styling

**Goal:** the card matches the auth pages at both breakpoints, and the sign-out control has a visible focus ring.

- [ ] Append the CSS from Section 2 to the Forms & auth section of `static/css/style.css`.
- [ ] Add the `.profile-row` mobile rule inside the existing `@media (max-width: 600px)` block.
- [ ] Check at 1280px, 900px, 600px, and 320px widths:
  - No horizontal scroll.
  - Long name (about 60 characters) and long email wrap.
  - Focus ring visible on Tab to sign-out.

**Files to modify:** `static/css/style.css`
**Dependencies:** Phase 1
**Expected outcome:** the profile card looks consistent with sign-in/register and passes the width checks.

### Phase 3 — Mobile sign-out (fix for F5)

**Goal:** a signed-in user on a phone can sign out from any page, not only from the profile card.

Proposed change (needs approval, see Section 7 item 1):

- [ ] In `templates/base.html`, give the signed-in sign-out link a class: `<a href="{{ url_for('logout') }}" class="nav-signout">Sign out</a>`.
- [ ] In `static/css/style.css`, change the mobile rule so the sign-out link stays visible:
  ```css
  .nav-links a:not(.nav-cta):not(.nav-signout) { display: none; }
  ```
  Keep the name `.nav-user` visible too (it is a `span`, not an `a`, so it is already visible; confirm at 320px that it does not collide with the brand).
- [ ] Confirm at 320px: brand, name and "Sign out" fit in the navbar, or the name hides below 380px with `.nav-user { display: none; }` inside a new `@media (max-width: 380px)` block.

**Files to modify:** `templates/base.html`, `static/css/style.css`
**Dependencies:** none; can ship with Phase 2
**Expected outcome:** "Sign out" is reachable in the nav on phones for signed-in users.

**Why this matters:** without it, a phone user can only sign out from `/profile`. Sessions would then persist on shared devices.

### Phase 4 — Tests

**Goal:** spec Section 14 is covered by automated tests.

Create `tests/test_profile.py` using the existing `client`, `make_client`, `db_path` fixtures and the `register` / `login` helper pattern from `tests/test_auth.py`. (Copy the helpers, or move them to `tests/helpers.py` if reuse grows.)

- [ ] Unit: `_format_member_since("2026-12-13 07:06:17") == "13 December 2026"`.
- [ ] Unit: `_format_member_since("")` and `_format_member_since("garbage")` return `"Unknown"`.
- [ ] Unit: `_format_member_since("2026-01-05 00:00:00") == "5 January 2026"` (single-digit day, Windows-safe check).
- [ ] Unit: `_initials("Aarav Sharma") == "AS"`, `_initials("Madonna") == "M"`, `_initials("  ") == "?"`.
- [ ] Integration: anonymous `GET /profile` → `303`, `Location: /login`.
- [ ] Integration: signed-in `GET /profile` → `200`; body contains name, email, `13 December 2026`-style date (use the seeded/registered date, computed in the test).
- [ ] Integration: response header `Cache-Control` is `private, no-store`.
- [ ] Integration: body does not contain the `password_hash` value (read it from the DB in the test).
- [ ] Integration: two users on separate clients each see only their own name and email.
- [ ] Integration: expired session → `303`.
- [ ] Security: name `<script>alert(1)</script>` renders as `&lt;script&gt;`, not as a tag.
- [ ] Malformed `created_at` (set directly in the test DB) → page `200` with "Unknown".
- [ ] Structure: body has exactly one `<h1>`, and a `<dl>` with three `<dt>` entries.
- [ ] Regression: all 21 tests in `tests/test_auth.py` still pass.
- [ ] Phase 3 (if approved): `GET /` as signed-in user contains `class="nav-signout"`.

**Files to create:** `tests/test_profile.py`
**Dependencies:** Phase 1 (Phase 3 test only if Phase 3 approved)
**Expected outcome:** `pytest` passes with the new tests and the existing 21.

### Phase 5 — Documentation

- [ ] `CLAUDE.md` architecture section: mention `templates/profile.html` and the profile route's data (name, email, member since). Remove `/profile` from the "placeholder routes" sentence, since Step 4 is implemented.
- [ ] Update the spec status in `.claude/specs/profile-page-design.md` to "Approved; implemented" once Phases 1–4 pass.

**Files to modify:** `CLAUDE.md`, `.claude/specs/profile-page-design.md`

---

## 4. Verification checklist (end of implementation)

- [ ] `pytest` — all tests pass (21 existing + new profile tests).
- [ ] Dev server (`python app.py`) — signed-in `/profile` renders at desktop and at ~375px width.
- [ ] Anonymous `/profile` → `/login`.
- [ ] Sign out from the profile card → `/login`; `/profile` again → `/login`.
- [ ] Keyboard only: Tab to "Sign out", focus ring visible, Enter activates.
- [ ] View source: no `password_hash` value; no stack trace on errors.
- [ ] `git diff` touches only the files listed in Section 3 (plus `CLAUDE.md` and the spec).

---

## 5. Files summary

| Action | File | Phase |
|---|---|---|
| Modify | `app.py` | 1 |
| Create | `templates/profile.html` | 1 |
| Modify | `static/css/style.css` | 2, 3 |
| Modify | `templates/base.html` | 3 (if approved) |
| Create | `tests/test_profile.py` | 4 |
| Modify | `CLAUDE.md` | 5 |
| Modify | `.claude/specs/profile-page-design.md` (status) | 5 |

---

## 6. Risks specific to this plan

| Risk | Mitigation |
|---|---|
| `strftime("%-d")` breaks on Windows | Use `f"{dt.day}"` (F3); unit test with a single-digit day. |
| Reusing `auth-*` classes on a non-auth page | Accepted for now; the new `profile-*` rules keep the page's own styling separate. |
| Sign-out only reachable from the profile card on phones | Phase 3 (F5). |
| Avatar adds visual weight not in spec | Optional; cut it if D1 is answered "no". |
| Date shown twice on the page | Open question D2. |

---

## 7. Decisions needed before implementation

Phases 1, 2, 4 and 5 can start on approval as written. These need your answer:

1. **Phase 3 (mobile sign-out fix):** this changes `base.html` and the mobile nav CSS, which is beyond the profile spec but fixes a bug in the auth feature. Approve?
2. **D1 — Avatar initials:** include (as designed) or cut?
3. **D2 — Duplicate date:** keep "Member since" in the identity block and the detail list, or only in the detail list?
4. **Spec open questions 1–5** (`.claude/specs/profile-page-design.md`, Section 17): the plan assumes read-only, no password change, sign-out in the card and nav, `13 December 2026` date format, and no expense summary yet. Confirm or change.
5. **Frontend-design skill (F6):** not available in this session. Proceed with the design as written, or wait for the skill to be available and re-run the design pass?

---

## 8. Out of scope for this plan

- Name or email editing, password change, account deletion (spec Non-Goals).
- Expense summary on the profile (Steps 7–9).
- Login throttling and the `Secure` cookie flag (auth spec Phase 6).
- Linting and type checking: no tooling is configured in the repo.
