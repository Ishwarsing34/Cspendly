# Feature: Profile Page Design

- **Feature name:** Profile Page Design
- **Created:** 2026-12-13
- **Last updated:** 2026-12-13
- **Status:** Implemented (read-only profile; see `.claude/plan/profile-page-design-plan.md`)
- **Version:** 1.0

---

## 1. Overview

**Feature description.** A signed-in user's profile page at `/profile` that shows their account details: name, email, and when the account was created. It replaces the current plain-text placeholder ("Profile page — coming in Step 4").

**Business problem.** After signing in, users land on `/profile`, which currently returns a plain-text placeholder. There is no way to see which account is signed in, which matters once expenses are tracked per user (Steps 7–9).

**Current state (existing, verified in code):**
- `/profile` is protected by `require_user` and returns `PlainTextResponse("Profile page — coming in Step 4")` (`app.py`).
- `get_current_user(request)` already returns the signed-in user row with `name`, `email`, `password_hash`, `created_at` and `id` (`app.py`, `database/db.py`).
- The nav shows the user's name and a "Sign out" link on every page (`templates/base.html`).
- `created_at` is stored as SQLite text in UTC, format `YYYY-MM-DD HH:MM:SS`.
- The `users` table has no profile fields beyond these; there are no avatars, phone numbers, or preferences.

**Proposed solution.** Render a read-only profile card using the existing `auth-card` styling and `base.html` layout. The route passes the already-loaded current user into the template. No new table, no new query, no editing in this step.

**Expected outcome.** A signed-in user sees their own name, email and member-since date on `/profile`, styled like the auth pages. Anonymous users are redirected to `/login` as they are now.

## 2. Goals and Non-Goals

**Goals**
- Show the signed-in user's account details on `/profile`.
- Reuse the existing layout, card and form-group styles; no new CSS framework.
- Keep the page strictly self-only: a user can view only their own profile.
- Provide the page structure that later steps (expense summary, edit name) can extend.

**Non-Goals (out of scope for this feature)**
- Editing name, email, or password (see Open Questions).
- Avatar or photo upload.
- Expense totals or statistics on the profile (Steps 7–9 not built).
- Viewing other users' profiles, or any `/users/{id}` route.
- Account deletion.
- Changes to authentication, sessions or the `users` table.

## 3. User Stories

- As a signed-in user, I want to see my name and email on my profile, so that I can confirm which account I am using.
- As a signed-in user, I want to see when my account was created, so that I know how long I have been tracking expenses.
- As a visitor who is not signed in, I want `/profile` to send me to the login page, so that I can sign in and then see my profile.
- As a signed-in user, I want the profile page to show only my own details, so that my information is not visible to anyone else.

## 4. Functional Requirements

### 4.1 Displayed fields
| Field | Source | Display format | Notes |
|---|---|---|---|
| Full name | `users.name` | Text as stored | HTML-escaped by Jinja autoescape |
| Email address | `users.email` | Text as stored (lowercase) | Shown read-only |
| Member since | `users.created_at` | `D Month YYYY` (e.g. `13 December 2026`) | Converted from UTC; date only, no time |

### 4.2 Page content
- Heading: "Your profile".
- Subtitle: "Your account details".
- A card with the three fields as label/value pairs.
- A "Sign out" button or link in the card footer (same target as the nav link, `/logout`).

### 4.3 Business rules
- The page always shows the account of the session owner. There is no URL parameter that selects another user.
- Account fields are read-only on this page.
- A missing or malformed `created_at` must not break the page; it shows "Unknown" for that field.

### 4.4 Input and output
- **Input:** `GET /profile` with a valid session cookie. No query parameters, no body.
- **Output:** HTML page, status `200`.

## 5. Non-Functional Requirements

- **Performance:** No extra database query. The page uses the user row already loaded by `require_user`. Target: no measurable change to response time.
- **Scalability:** Not a factor; the page is per-user and read-only.
- **Security:**
  - Only the session owner's data is rendered (see Section 11).
  - The password hash is never passed to the template; the template receives only the fields it displays.
  - The page is not cacheable by shared caches (`Cache-Control: private, no-store`).
- **Accessibility:**
  - Label/value pairs use `<dl>`, `<dt>`, `<dd>` so screen readers announce each field.
  - Heading order is `h1` as the page title.
  - Sign-out control is text, not icon-only, and keyboard reachable.
  - Colour contrast follows the existing palette.
- **Reliability:** The page must render even if `created_at` is empty or unparseable.
- **Maintainability:** Uses the existing `base.html` block structure (`{% block content %}`) and existing CSS classes. Any new CSS is appended to `static/css/style.css` with a `profile-` prefix.

## 6. Technical Architecture

### 6.1 Approach selection

| Option | Pros | Cons | Verdict |
|---|---|---|---|
| **A. Server-rendered Jinja template with the current user row** | No new query; matches the existing auth pages; no JavaScript | Page reloads on any future change | **Selected** |
| B. JSON endpoint (`/api/me`) plus a client-side page | Reusable by a future SPA | Adds an API surface and JavaScript for three fields; does not match the codebase | Rejected |
| C. Separate `profile` table | Room for extra fields | Unneeded; no extra fields exist | Rejected |

Option A is chosen because the data is three fields already in memory, and the project is a server-rendered Jinja app.

### 6.2 Request flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as FastAPI app
    participant D as SQLite
    B->>A: GET /profile (session cookie)
    A->>D: sessions JOIN users (via require_user)
    alt valid session
        A-->>B: 200 profile.html (name, email, created_at)
    else anonymous or expired
        A-->>B: 303 /login
    end
```

### 6.3 Component responsibilities

| Component | Responsibility |
|---|---|
| `app.py` `/profile` route | Depends on `require_user`; formats `created_at` into a display string; renders `profile.html` with a small, explicit context |
| `templates/profile.html` (new) | Extends `base.html`; renders the card and sign-out control |
| `templates/base.html` | Unchanged; nav already handles signed-in state |
| `static/css/style.css` | Adds a small number of `profile-*` rules only if the existing `auth-card` styles do not fit the `<dl>` layout |

### 6.4 Data flow
1. `require_user` resolves the session to a user row (existing).
2. The route builds a context: `name`, `email`, `member_since` (formatted string or "Unknown").
3. The template renders the card. No data is written.

### 6.5 Integration with existing systems
- Uses `require_user` and `get_current_user` from `app.py`. No change to their behaviour.
- Uses the `current_user()` template global only through `base.html`; the profile template does not need it.
- Does not touch login, logout, or sessions.

## 7. Database Design

- **New tables:** none.
- **Changes to existing schemas:** none.
- **Queries:** none new. The row loaded by `require_user` already contains the needed columns.
- **Indexes and constraints:** none needed.
- **Migration strategy:** none.
- **Data integrity:** the page only reads. Because `created_at` is set by the database default, it is always present for rows created through the app; the "Unknown" fallback covers manually edited rows.

## 8. API Design

### 8.1 `GET /profile` (replaces the placeholder)

- **Description:** Shows the signed-in user's account details.
- **Authentication:** required. The session cookie is read through `require_user`.
- **Authorization:** the page shows only the session owner's data. No user id is accepted from the request.
- **Request:** no parameters, no body.
- **Response (success):** `200`, `text/html; charset=utf-8`, the profile page. Response header `Cache-Control: private, no-store`.
- **Response (unauthenticated):** `303`, `Location: /login`.
- **Validation rules:** none; the route accepts no input.
- **Error responses:**
  - Database failure while resolving the session: `500` (default FastAPI handling; no stack trace to the client). The request fails closed.
  - Any other unexpected template error: `500`.
- **HTTP status codes:** `200`, `303`, `500`.

Method and path are unchanged, so no other route is affected.

## 9. Frontend Design

### 9.1 Pages and components
- **New page:** `profile.html`, extending `base.html`.
- **Reused:** `.auth-section`, `.auth-container`, `.auth-header`, `.auth-title`, `.auth-subtitle`, `.auth-card`, `.btn-submit` (or `.btn-ghost` for the secondary sign-out action). Using `auth-*` class names for a non-auth page is acceptable as a first pass; a rename to shared `page-*` classes can follow if more pages need them.
- **New CSS (only if needed):** `.profile-details` for the `<dl>` grid, `.profile-row` for each label/value pair.
- **Changed:** none.

### 9.2 Component hierarchy
```
base.html
└── {% block content %}
    └── section.auth-section
        └── div.auth-container
            ├── div.auth-header
            │   ├── h1.auth-title "Your profile"
            │   └── p.auth-subtitle "Your account details"
            └── div.auth-card
                ├── dl.profile-details
                │   ├── div.profile-row  dt "Full name"       dd {{ name }}
                │   ├── div.profile-row  dt "Email address"   dd {{ email }}
                │   └── div.profile-row  dt "Member since"    dd {{ member_since }}
                └── a.btn-ghost "Sign out" → /logout
```

### 9.3 State management
- Server-rendered. No client-side state, no JavaScript on this page.

### 9.4 User interaction flows
1. Signed-in user clicks "Profile" (or lands after login) → `/profile` → sees their details.
2. Signed-in user clicks "Sign out" → `/logout` → `/login`.
3. Anonymous user opens `/profile` → `/login`.

### 9.5 Loading, error and empty states
- **Loading:** normal page navigation; no spinner.
- **Error:** if the server fails, the standard error page shows. No partial data is rendered.
- **Empty:** a missing `created_at` displays "Unknown". A missing name cannot occur because registration requires it; if it does, the field displays an empty value rather than breaking the page.

### 9.6 Responsive behaviour
- The `<dl>` stacks label above value below the existing mobile breakpoint, and uses two columns (label, value) above it.
- The card keeps the existing `auth-card` maximum width.

### 9.7 Accessibility
- `<dl>` for label/value pairs.
- One `h1` per page.
- The sign-out control has visible text and a focus style from the existing button styles.
- Text contrast meets WCAG AA using the existing palette.

## 10. Backend Design

### 10.1 Services and business logic
- None new. The route formats `created_at` with a small helper, `_format_member_since(created_at: str) -> str`, that parses `YYYY-MM-DD HH:MM:SS` and returns `D Month YYYY`, or `"Unknown"` on parse failure.

### 10.2 Routes and dependencies
- `/profile` route: `dependencies=[Depends(require_user)]` is replaced by a parameter: `user = Depends(require_user)`, so the route can read the user row. Behaviour for anonymous users is unchanged.

### 10.3 Middleware
- None.

### 10.4 Background jobs
- None.

### 10.5 Caching strategy
- No server cache. The response carries `Cache-Control: private, no-store`.

### 10.6 Event-driven communication
- Not required.

### 10.7 Error handling
- Unparseable `created_at` is caught inside the helper and returns "Unknown"; it is not an error.
- Other errors use the standard `500` path.

### 10.8 Logging and observability
- No new logging. Do not log the rendered page or the user's details.

## 11. Security Considerations

- **Authentication:** unchanged; `require_user` enforces it.
- **Authorization:** the route has no parameter that selects a user. The row comes from the session only, so one user cannot view another's profile by changing a URL.
- **Input validation:** none; the route accepts no input.
- **Output encoding:** Jinja autoescape is on (default for `.html` templates). The name is user-supplied, so it is escaped.
- **Sensitive data:** `password_hash` is not passed to the template and is not rendered. The template receives only `name`, `email` and `member_since`.
- **Caching:** `Cache-Control: private, no-store` prevents shared caches from storing a signed-in page.
- **Rate limiting:** not needed; a simple read per request.
- **Potential vulnerabilities:** none new. XSS risk from the name is handled by autoescape. Clickjacking is unchanged from the rest of the site.

## 12. Edge Cases and Failure Scenarios

| Scenario | Expected behaviour |
|---|---|
| Anonymous user opens `/profile` | `303` → `/login` |
| Expired session | `303` → `/login` |
| Session cookie tampered | `303` → `/login` |
| `created_at` is malformed or empty | "Unknown" shown; page still `200` |
| Name contains HTML (e.g. `<script>`) | Rendered as escaped text |
| Name contains very long text (e.g. 500 characters) | Wraps within the card; no horizontal overflow |
| Email with uppercase letters | Already stored lowercase; shown as stored |
| Database unavailable during session lookup | `500`; page not rendered; no data leaked |
| Concurrent requests from the same user | Each request is independent and read-only |
| User signed in on two devices | Each device sees the same profile |
| User signed out elsewhere while viewing | The next request redirects to `/login` |

**Recovery strategies:** the page is read-only, so no data repair is needed. A failed request is simply retried by reloading.

## 13. Implementation Plan

Phases are small so each can be checked on its own. **No phase starts until the user approves this spec.**

### Phase 1 — Profile route and template
- [ ] Add `_format_member_since()` helper in `app.py`.
- [ ] Replace the `/profile` placeholder with a route that takes `user = Depends(require_user)`, builds the context, and renders `profile.html`.
- [ ] Set `Cache-Control: private, no-store` on the response.
- [ ] Create `templates/profile.html` with the structure in Section 9.2.

**Files to create:** `templates/profile.html`
**Files to modify:** `app.py`
**Dependencies:** the auth feature (implemented)
**Expected outcome:** a signed-in user sees their details at `/profile`; anonymous users are redirected.

### Phase 2 — Styling
- [ ] Check the card and `<dl>` layout at desktop and mobile widths.
- [ ] Add `.profile-details` and `.profile-row` rules to `static/css/style.css` only if the existing classes don't fit.

**Files to modify:** `static/css/style.css` (if needed)
**Dependencies:** Phase 1
**Expected outcome:** the profile card matches the auth pages on both breakpoints.

### Phase 3 — Tests
- [ ] Add profile tests to `tests/test_profile.py`.

**Files to create:** `tests/test_profile.py`
**Dependencies:** Phase 1
**Expected outcome:** tests in Section 14 pass.

## 14. Testing Strategy

Uses the existing `pytest` setup and the `client` / `make_client` / `db_path` fixtures in `tests/conftest.py`.

- **Unit tests**
  - `_format_member_since("2026-12-13 07:06:17")` returns `"13 December 2026"`.
  - `_format_member_since("")` and `_format_member_since("garbage")` return `"Unknown"`.
- **Integration tests** (`TestClient`)
  - Anonymous `GET /profile` → `303` to `/login`.
  - Signed-in `GET /profile` → `200`; body contains the user's name, email and formatted date.
  - Body does not contain the password hash.
  - Response has `Cache-Control: private, no-store`.
  - Two users: each sees only their own name and email.
  - Expired session → `303`.
- **Security tests**
  - A name containing `<script>alert(1)</script>` appears escaped (`&lt;script&gt;`) and not as a tag.
  - The page has no path or query parameter that selects another user (route list check).
- **End-to-end tests**
  - Manual run on the dev server: register, log in, check profile, sign out, confirm redirect.
- **Performance tests**
  - Not required; no new query.
- **Edge case validation**
  - Malformed `created_at` (inserted directly into the test database) renders "Unknown".

## 15. Acceptance Criteria

1. A signed-in `GET /profile` returns status `200`.
2. The page shows the user's full name, email address, and member-since date formatted as `D Month YYYY`.
3. An anonymous `GET /profile` returns `303` with `Location: /login`.
4. The page does not contain the user's `password_hash` value.
5. The response includes `Cache-Control: private, no-store`.
6. Two users signed in on different clients each see only their own name and email.
7. A name containing HTML is displayed as escaped text, not interpreted as markup.
8. A malformed `created_at` shows "Unknown" and the page still returns `200`.
9. The page uses `<dl>`, `<dt>` and `<dd>` for the three fields, and has exactly one `h1`.
10. The "Sign out" control links to `/logout` and is reachable by keyboard.
11. All existing tests (21 in `tests/test_auth.py`) still pass, plus the new profile tests.
12. The `/profile` URL and the `require_user` dependency are unchanged in behaviour for anonymous users.

## 16. Risks and Trade-offs

**Technical risks**
- Reusing `auth-*` classes on a non-auth page could confuse future maintainers. Mitigation: a comment in `profile.html`, and a note to rename shared classes when a second non-auth page needs them.
- Date formatting relies on the stored `created_at` format. If the format changes, the helper returns "Unknown" rather than failing. Mitigation: a unit test on the stored format.

**Architectural trade-offs**
- Server-rendered profile means editing later needs a form POST and a redirect, not a JavaScript update. This matches the rest of the app.
- Not exposing `id` on the page avoids leaking internal ids; it also means the page cannot link to user-specific sub-pages without adding one.

**Dependencies and limitations**
- Depends on the existing `require_user` and `users` table.
- Shows only three fields because the schema has only those fields.

**Mitigations**
- Tests in Section 14 cover the risks above.

## 17. Assumptions and Open Questions

### Explicit assumptions
- "Profile page design" means Step 4 of `CLAUDE.md`: the page that replaces the `/profile` placeholder.
- The page is read-only in this step.
- The three displayed fields are the only ones the user wants shown; there is no avatar, phone number, or currency preference because none exist in the schema.
- The date format `D Month YYYY` is acceptable for "Member since".

### Decisions requiring your approval
1. **Editing:** should name be editable on this page now (needs a `POST /profile` route and a validation rule like registration), or in a later step?
2. **Password change:** should a "Change password" action be part of this page (needs current-password check and session handling)?
3. **Sign-out placement:** keep "Sign out" inside the card as well as the nav, or nav only?
4. **Date format:** `13 December 2026` (drafted), or a short format like `13 Dec 2026`?
5. **Empty expense summary:** should the page reserve space for an expense summary now (shown as "No expenses yet"), or wait for Steps 7–9?

## 18. Definition of Done

- All functional requirements in Section 4 implemented.
- Acceptance criteria in Section 15 satisfied.
- Tests in Section 14 written and passing with `pytest`.
- Linting and type checking: not configured in the repo; noted as a gap, not a blocker.
- Security requirements in Section 11 satisfied.
- Documentation updated: `CLAUDE.md` placeholder list no longer lists `/profile`, and the architecture section mentions `profile.html`.
- No unrelated functionality broken: auth, logout, register, public pages and static assets still work.
