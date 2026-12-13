# Feature: End-to-End Authentication and Authorization

- **Created:** 2026-12-13
- **Last updated:** 2026-12-13
- **Status:** Approved; Phases 1–5 implemented (Phase 6 not started)
- **Version:** 1.0

---

## 1. Overview

**Feature description.** A complete session-based authentication system (register, login, logout, session persistence across requests) and an ownership-based authorization layer that restricts each user to their own data. Covers the protected pages (profile now, expense routes in Steps 7–9).

**Business problem.** Spendly has registration and a password check on login, but nothing remembers who is signed in. Login redirects to `/profile`, which is a placeholder, and `/logout` is a placeholder. Without a session, no user-specific data (expenses) can be safely stored or shown.

**Current state (existing, verified in code):**
- `POST /register` validates input, hashes the password with PBKDF2-SHA256 (`auth.py`), and inserts into `users` (`database/db.py`).
- `POST /login` verifies the password and redirects to `/profile` with **no session set** (`app.py`, line 118 comment).
- `/logout`, `/profile`, `/expenses/add`, `/expenses/{id}/edit`, `/expenses/{id}/delete` are placeholder routes returning plain text.
- `base.html` shows "Sign in" and "Get started" links unconditionally.
- No sessions, roles, or ownership columns exist.

**Proposed solution.** Server-side sessions stored in SQLite. On login, a random opaque token is created, its SHA-256 hash is stored in a `sessions` table, and the raw token is sent to the browser in an `HttpOnly`, `SameSite=Lax` cookie. A FastAPI dependency resolves the current user on each request. Authorization is ownership-based: a resource is visible only to the user who owns it.

**Expected outcome.** Users can register, sign in, stay signed in across page loads, sign out (server-side invalidation), and reach only their own pages and records. Unauthenticated access to protected pages redirects to login.

## 2. Goals and Non-Goals

**Goals**
- Persistent, revocable login sessions.
- Logout that invalidates the session on the server.
- Route-level protection for authenticated pages.
- Object-level authorization so users cannot read or modify another user's data.
- Navigation that reflects sign-in state.
- Secure defaults: hashed passwords, hashed session tokens, HttpOnly cookies, generic login errors.

**Non-Goals (explicitly out of scope)**
- Email verification and password reset (needs an email provider; see Open Questions).
- OAuth / social login and multi-factor authentication.
- Role-based access control and an admin area (no requirement for it yet; see Open Questions).
- Rate limiting infrastructure beyond a simple login throttle (Section 11).
- The profile page content and expense CRUD UI. This spec defines only the auth guard and ownership checks those features will use.
- Changing the existing password hashing algorithm.

## 3. User Stories

- As a new visitor, I want to create an account, so that I can track my expenses privately.
- As a registered user, I want to sign in, so that I can access my account.
- As a signed-in user, I want to stay signed in while I move between pages, so that I don't have to log in repeatedly.
- As a signed-in user, I want to sign out, so that others using this device cannot access my account.
- As a signed-in user, I want the navigation to show my account and a sign-out link, so that I know my state.
- As a visitor, I want to be sent to the login page when I open a protected page, so that I can sign in and continue.
- As a user, I want to be unable to see or change another user's expenses, so that my financial data stays private.
- As a user whose session has ended, I want to be asked to sign in again, so that stale sessions do not grant access.

## 4. Functional Requirements

### 4.1 Registration (existing, with additions)
- Fields: name (required, non-empty after trim), email (valid format, unique, case-insensitive), password (min 8 characters).
- On success: redirect to `/login` (existing behaviour). Optionally auto-sign-in is **not** in scope for this version.
- Duplicate email returns the existing error message with status 400.

### 4.2 Login
- Fields: email, password.
- On success: create a session, set the session cookie, redirect to `/profile` (303).
- On failure: return the same message ("Invalid email or password.") with status 401 whether the email is unknown or the password is wrong.
- A signed-in user visiting `/login` or `/register` is redirected to `/profile`.

### 4.3 Session Lifecycle
- A session is created only on successful login.
- Session lifetime: 7 days of inactivity-free absolute expiry (see Open Questions for the choice of absolute vs sliding expiry).
- Each request with a valid, unexpired session resolves to the owning user.
- Expired or unknown tokens are treated as anonymous; the expired row is deleted opportunistically.
- Logging in creates a new session and deletes any old session presented in the request (prevents session fixation).

### 4.4 Logout
- `GET /logout` (per the existing placeholder route) deletes the session row for the presented token, clears the cookie, and redirects to `/login`.
- Logging out when not signed in is a no-op that still redirects to `/login`.
- Note: a `GET` logout is accepted here to match the existing placeholder route. Its CSRF exposure is low-impact (it only signs the user out). A `POST` form is preferred if the route is changed later.

### 4.5 Route Protection
- Protected routes: `/profile`, `/expenses/*`. Anonymous requests are redirected to `/login` (303). The original path is not preserved in this version.
- Public routes: `/`, `/register`, `/login`, `/terms`, `/privacy`, `/static/*`.

### 4.6 Authorization (ownership)
- Every expense row (Steps 7–9) stores `user_id`.
- Reads, edits and deletes filter by both the expense id and the current user's id.
- If the expense does not exist **or** belongs to another user, respond with **404**, not 403, so resource existence is not disclosed.
- Users cannot choose `user_id` in requests; it is always taken from the session.

### 4.7 Navigation UI
- Anonymous: "Sign in" and "Get started" (current behaviour).
- Signed in: show the user's name and a "Sign out" link to `/logout`; hide the sign-in and register links.

## 5. Non-Functional Requirements

- **Performance:** Session lookup is one indexed primary-key or unique-index query per request. Target: under 5 ms added p95 on the dev database.
- **Scalability:** Adequate for a single-process SQLite deployment. Sessions live in the database, so multiple workers can share them. Moving to Redis is a later option, not required now.
- **Security:** See Section 11.
- **Accessibility:** Error messages are rendered in the existing form templates and must be associated with their fields (`aria-describedby`). The nav change keeps keyboard focus order sensible.
- **Reliability:** Logout and session expiry must not leave orphaned rows indefinitely; expired rows are pruned on login.
- **Maintainability:** Password and token helpers live in `auth.py` (stdlib only). Session persistence lives in `database/db.py`, following the existing pattern. No new third-party dependencies.

## 6. Technical Architecture

### 6.1 Approach selection

| Option | Pros | Cons | Verdict |
|---|---|---|---|
| **A. Server-side sessions in SQLite, opaque token in cookie** | Revocable immediately on logout; no new dependency; fits existing SQLite setup | One DB read per request | **Selected** |
| B. Signed cookie (Starlette `SessionMiddleware`) | No DB read | Needs `itsdangerous` dependency; cannot revoke a session server-side without extra state | Rejected |
| C. JWT | Stateless | Revocation is hard; more code; overkill for a single-server app | Rejected |

Option A is chosen because logout must truly end access, the project prefers the standard library, and a session table is small.

### 6.2 Login flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as FastAPI app
    participant D as SQLite
    B->>A: POST /login (email, password)
    A->>D: get_user_by_email
    A->>A: verify_password (PBKDF2)
    alt valid
        A->>D: insert session(hash(token), user_id, expires_at)
        A-->>B: 303 /profile + Set-Cookie: session=token (HttpOnly, SameSite=Lax)
    else invalid
        A-->>B: 401 login.html "Invalid email or password."
    end
```

### 6.3 Request authentication

```mermaid
flowchart LR
    R[Request] --> C{session cookie?}
    C -- no --> N[current_user = None]
    C -- yes --> H[hash token]
    H --> Q{row exists and not expired?}
    Q -- no --> N
    Q -- yes --> U[current_user = owner]
    N --> G{route protected?}
    G -- yes --> L[303 /login]
    G -- no --> P[render page]
    U --> P
```

### 6.4 Component responsibilities

| Component | Responsibility |
|---|---|
| `auth.py` | Password hashing (existing); `new_session_token()` and `hash_token()` helpers |
| `database/db.py` | `sessions` table; `create_session`, `get_session_user`, `delete_session`, `delete_expired_sessions` |
| `app.py` | Login/logout routes; `get_current_user` dependency; `require_user` dependency that redirects; ownership checks in future expense routes |
| `templates/base.html` | Conditional nav based on `current_user` (passed via a context processor or template param) |

### 6.5 Integration with existing code
- `init_db()` gains the `sessions` table creation (idempotent `CREATE TABLE IF NOT EXISTS`).
- `login_submit` replaces the comment on line 118 with session creation.
- `logout` and `profile` placeholder routes are replaced.
- Existing `url_for` helper and template structure are unchanged.

## 7. Database Design

### 7.1 New table: `sessions`

```sql
CREATE TABLE IF NOT EXISTS sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  TEXT    NOT NULL UNIQUE,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    expires_at  TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
```

- `token_hash` is the SHA-256 of the raw token. A database leak does not expose usable session tokens.
- `expires_at` is stored as ISO-8601 UTC text for comparison with `datetime('now')`.
- `ON DELETE CASCADE` requires `PRAGMA foreign_keys = ON`, which `get_db()` already sets.

### 7.2 Changes to existing schemas
- `users`: **no change** in this feature.
- Future `expenses` table (Step 7) must include `user_id INTEGER NOT NULL REFERENCES users(id)` and an index on `user_id`. Recorded here so that Step 7 follows the rule.

### 7.3 Migration strategy
- Schema is created via `init_db()` with `IF NOT EXISTS`. No destructive migration.
- Existing `users` rows are unaffected. Existing users sign in normally after the change.

### 7.4 Data integrity
- Unique `token_hash` prevents token collisions.
- Foreign key ensures no sessions for missing users.
- Session deletion on logout is by hash; rows for other sessions of the same user remain (multi-device sign-in is allowed).

## 8. API Design

Authentication uses the `session` cookie. Form posts use `application/x-www-form-urlencoded`, as in the existing code.

### 8.1 `POST /register` (existing, unchanged contract)
- **Auth:** public. Signed-in users are redirected to `/profile`.
- **Body:** `name`, `email`, `password`.
- **Validation:** name non-empty; email matches `^[^@\s]+@[^@\s]+\.[^@\s]+$`; password ≥ 8 chars; email unique.
- **Success:** `303` → `/login`.
- **Errors:** `400` with the form re-rendered and an error message.

### 8.2 `GET /login`
- **Auth:** public. Signed-in users are redirected (`303`) to `/profile`.
- **Response:** `200` login page.

### 8.3 `POST /login`
- **Auth:** public.
- **Body:** `email`, `password`.
- **Success:** `303` → `/profile`; `Set-Cookie: session=<token>; HttpOnly; SameSite=Lax; Path=/; Max-Age=604800`. `Secure` is added when served over HTTPS (config flag).
- **Errors:**
  - `401` for unknown email or wrong password (same message for both).
  - `429` when the throttle in Section 11 triggers (future, if approved).

### 8.4 `GET /logout`
- **Auth:** optional. Works with or without a session.
- **Success:** `303` → `/login`; deletes the session row; `Set-Cookie: session=; Max-Age=0; Path=/`.

### 8.5 `GET /profile` (placeholder replaced by auth guard only)
- **Auth:** required.
- **Anonymous:** `303` → `/login`.
- **Authenticated:** `200`. Page content belongs to Step 4; this spec only requires the guard.

### 8.6 Future expense routes (Steps 7–9): authorization contract
- `GET /expenses/{id}/edit`, `GET /expenses/{id}/delete` (and the corresponding POST forms when they exist):
  - **Auth:** required (anonymous → `303 /login`).
  - **Ownership:** expense must belong to current user.
  - **Errors:** `404` if not found or not owned. `401` is not used for this case.
- `GET /expenses/add`: **Auth:** required.

Note: the current `delete` route is a `GET`. Changing destructive actions to `POST` is recommended when Step 9 is implemented, and is listed as an open question.

## 9. Frontend Design

### 9.1 Pages and components
- **Existing, reused:** `login.html`, `register.html`, `base.html`.
- **Changed:** `base.html` navigation (conditional links).
- **Not changed:** landing, terms, privacy.

### 9.2 Component hierarchy
```
base.html
└── nav
    ├── anonymous: Sign in | Get started
    └── signed-in: <user name> | Sign out
```

### 9.3 State management
- Server-rendered. The only client state is the browser cookie. No JavaScript session store.

### 9.4 User interaction flows
1. Visitor → `/register` → submit → `/login`.
2. `/login` → submit → `/profile`.
3. Any protected page while anonymous → `/login`.
4. "Sign out" → `/logout` → `/login`.

### 9.5 Loading, error and empty states
- **Loading:** Standard browser navigation; no spinner required for these form posts.
- **Error:** Existing inline error banner in the forms. Field values are preserved on error (existing behaviour for register; apply the same to login's email).
- **Empty:** Not applicable to this feature.

### 9.6 Responsive behaviour
- Nav links must remain usable at mobile widths. The signed-in state adds at most one extra link; verify it wraps correctly in `style.css`.

### 9.7 Accessibility
- Error text is associated with the form via `aria-describedby`.
- Sign-out link has visible text, not an icon only.
- Focus is not trapped; no modal is introduced.

## 10. Backend Design

### 10.1 Services and business logic
- `create_session(user_id, token_hash, expires_at)`
- `get_session_user(token_hash, now)` → user row or `None`; joins `sessions` and `users`, filters `expires_at > now`.
- `delete_session(token_hash)`
- `delete_expired_sessions(now)` — called during login.

### 10.2 Routes and dependencies
- `get_current_user(request)` FastAPI dependency: reads cookie, hashes token, returns user or `None`.
- `require_user(request)` dependency: if `None`, raises a redirect to `/login`. Implemented via an exception handler that returns `RedirectResponse(303)`.
- Routes that need auth use `Depends(require_user)`.

### 10.3 Middleware
- None required. Dependencies are preferred to middleware because they are per-route and explicit.

### 10.4 Background jobs
- None. Expired sessions are pruned during login. A cron-style cleanup is out of scope.

### 10.5 Caching
- None. Session lookup is a single indexed query.

### 10.6 Event-driven communication
- Not required.

### 10.7 Error handling
- Unexpected database errors return `500` through FastAPI's default handler; no stack traces to clients.
- Login never reveals whether an email exists.

### 10.8 Logging and observability
- Log login success and failure with user id (never the password, email, or token).
- Log logout and session expiry pruning counts at `INFO`.
- Do not log raw cookie values.

## 11. Security Considerations

### 11.1 Authentication
- Passwords: existing PBKDF2-SHA256, 600,000 iterations, per-user salt.
- Session tokens: `secrets.token_urlsafe(32)`, ≥ 256 bits of entropy.
- Tokens are stored only as SHA-256 hashes.
- Cookie: `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` when HTTPS.
- Session is regenerated on login (old token deleted if presented).

### 11.2 Authorization
- Object-level ownership check on every expense query (Section 4.6).
- `user_id` is never accepted from client input.
- 404 instead of 403 for others' resources.

### 11.3 Input validation
- Existing server-side validation on register (name, email format, password length).
- Email normalised with `strip().lower()` before lookup and storage.
- Login does not enforce complexity rules (it must accept any previously registered password).

### 11.4 Rate limiting and abuse prevention
- **Recommended, needs approval:** limit failed logins per email and per IP (for example 5 failures in 15 minutes) using an in-process counter or a `login_attempts` table. Not in the default scope because it adds state.
- Generic error messages prevent account enumeration.

### 11.5 CSRF
- `SameSite=Lax` blocks cross-site POSTs carrying the cookie in modern browsers.
- Explicit CSRF tokens are not added in this version. Recorded as a residual risk (Section 16).

### 11.6 Sensitive data protection
- No passwords, tokens, or hashes in logs, responses, or templates.
- `.db` file remains gitignored (existing).

### 11.7 Potential vulnerabilities addressed
- Session fixation: new token on login.
- Session hijacking via XSS: `HttpOnly` cookie; the app has no user-generated HTML rendering yet.
- IDOR on expenses: ownership filter.
- Account enumeration on login: identical error messages.
- Timing attacks on password check: `hmac.compare_digest` (existing).

### 11.8 Known gaps
- No password reset, so a forgotten password means no recovery path.
- Anyone with a stolen session cookie can act as the user until it expires; logout only removes that device's session.

## 12. Edge Cases and Failure Scenarios

| Scenario | Expected behaviour |
|---|---|
| Login with unknown email | 401, generic message, no session created |
| Login with wrong password | 401, generic message |
| Login with empty fields | 401 (no user found); no crash |
| Expired session cookie | Treated as anonymous; row deleted; protected route → `/login` |
| Tampered or unknown cookie value | Hash does not match; anonymous |
| Logout without a cookie | 303 `/login`, no error |
| Logout twice | Second call is a no-op |
| Same user logs in on two browsers | Two independent session rows; logout on one leaves the other active |
| Concurrent logins for one user | Each creates its own row; unique token hash prevents collisions |
| Duplicate registration race (two requests, same email) | `UNIQUE` constraint → `IntegrityError` → "already exists" message (existing handling) |
| Database unavailable during session lookup | 500; request fails closed (no access granted) |
| Database failure during login session insert | 500; no cookie set; user is not signed in |
| User deleted while session exists | `ON DELETE CASCADE` removes session |
| Request to another user's expense id | 404 |
| Non-integer expense id in path | 422 (FastAPI default) |
| Cookie present but session creation partially failed | Fail closed: no cookie is sent unless the row was committed |
| Password of exactly 8 characters | Accepted |
| Very long password | Accepted; hashing cost is bounded by PBKDF2 iterations (consider a 1024-char cap as an open question) |

**Recovery strategies**
- Fail closed on every auth-path error.
- Users recover from a lost session by signing in again.
- Operators can clear all sessions with `DELETE FROM sessions;` if a token leak is suspected.

## 13. Implementation Plan

Work is split into phases so each can be reviewed and tested independently. **No phase starts until the user approves this spec.**

### Phase 1 — Session storage (database layer)
- [ ] Add `sessions` table and index to `init_db()`.
- [ ] Implement `create_session`, `get_session_user`, `delete_session`, `delete_expired_sessions` in `database/db.py`.
- [ ] Add `new_session_token()` and `hash_token()` to `auth.py` (stdlib only).

**Files to modify:** `database/db.py`, `auth.py`
**Dependencies:** none
**Expected outcome:** Session rows can be created, resolved, deleted and pruned; a unit check confirms the table is created idempotently.

### Phase 2 — Login and logout
- [ ] Replace the comment in `login_submit` with session creation and cookie setting.
- [ ] Delete expired sessions and any presented old session on login.
- [ ] Replace the `/logout` placeholder with session deletion, cookie clearing and redirect.
- [ ] Redirect signed-in users away from `/login` and `/register`.

**Files to modify:** `app.py`
**Dependencies:** Phase 1
**Expected outcome:** Login sets an HttpOnly cookie; logout invalidates the server-side row.

### Phase 3 — Route protection and current user
- [ ] Implement `get_current_user` and `require_user` dependencies.
- [ ] Apply `require_user` to `/profile` and the `/expenses/*` placeholders.
- [ ] Redirect anonymous users to `/login`.

**Files to modify:** `app.py`
**Dependencies:** Phase 2
**Expected outcome:** Protected routes return `303 /login` when anonymous and the placeholder body when signed in.

### Phase 4 — Navigation state
- [ ] Pass `current_user` into templates (context processor or per-route param).
- [ ] Update `templates/base.html` nav for signed-in and anonymous states.
- [ ] Add minimal CSS only if the new link breaks layout.

**Files to modify:** `templates/base.html`, `app.py`, possibly `static/css/style.css`
**Dependencies:** Phase 3
**Expected outcome:** Nav shows the user's name and "Sign out" when signed in.

### Phase 5 — Authorization contract for expenses
- [ ] Document the ownership rule in code comments on the placeholder expense routes.
- [ ] Add an `assert_owner`-style helper or query pattern for Step 7–9 to reuse. No expense table is created in this phase.

**Files to modify:** `app.py` (comments and helper only)
**Dependencies:** Phase 3
**Expected outcome:** Steps 7–9 have a ready, tested pattern for ownership checks.

### Phase 6 — Hardening (only if approved)
- [ ] Login throttling (Section 11.4).
- [ ] `Secure` cookie flag driven by a config setting.

**Files to modify:** `app.py`, `database/db.py` (if throttle is table-based)
**Dependencies:** Phases 1–3

## 14. Testing Strategy

Tests use `pytest` (in `requirements.txt`). No test files exist yet; the first tests will be created in Phase 1, so `tests/` will be a new directory.

- **Unit tests**
  - `hash_token` is deterministic and not equal to the raw token.
  - `new_session_token` produces unique, URL-safe values.
  - `get_session_user` returns `None` for expired or unknown hashes.
- **Integration tests** (FastAPI `TestClient` against a temp SQLite file via the `path` argument in `database/db.py`)
  - Register → login → cookie is set → `/profile` returns 200.
  - Anonymous `/profile` → 303 to `/login`.
  - Logout deletes the row; reusing the old cookie → 303 to `/login`.
  - Wrong password → 401, no cookie, no row.
  - Login on a second device does not revoke the first.
  - Login regenerates the token (old cookie no longer valid).
- **Security tests**
  - Cookie attributes: `HttpOnly`, `SameSite=Lax`.
  - Error message identical for unknown email and wrong password.
  - Expense ownership (once Step 7–9 exists): other user's id → 404.
  - Tampered cookie → anonymous.
- **End-to-end tests**
  - Manual or Playwright run: register, log in, navigate, log out, confirm protected page redirects.
- **Performance tests**
  - Not required for this scope; a single lookup per request is assumed fine. Add a timing check only if login throttling is approved.
- **Edge case validation**
  - Each row of Section 12 that is marked as tested.

## 15. Acceptance Criteria

1. Logging in with valid credentials sets a cookie named `session` that is `HttpOnly` and `SameSite=Lax`, and redirects to `/profile`.
2. The `sessions` table stores only a SHA-256 hash of the token; a query on the table returns no raw token values.
3. Requesting `/profile` without a valid session returns `303` to `/login`.
4. Requesting `/profile` with a valid session returns `200`.
5. `/logout` deletes the matching `sessions` row and clears the cookie; a subsequent request with the old cookie returns `303` to `/login`.
6. Login with an unknown email and login with a wrong password return identical `401` bodies.
7. Login with a valid password issues a token different from any token presented before login.
8. A session whose `expires_at` is in the past is not honoured.
9. Signed-out nav shows "Sign in" and "Get started"; signed-in nav shows the user's name and "Sign out".
10. Two simultaneous sessions for one user can both be used; signing out of one does not affect the other.
11. All new tests pass with `pytest`.
12. No existing test or manual flow for register is broken (register still redirects to `/login` on success).
13. No password, password hash, email, or raw token appears in application logs.

## 16. Risks and Trade-offs

**Technical risks**
- **Logout is a `GET`:** a malicious page can log the user out (low impact). Mitigation: keep as `GET` to match the placeholder; switch to `POST` later.
- **No CSRF token:** relies on `SameSite=Lax`. Older browsers may not enforce it. Mitigation: a CSRF token for state-changing forms when Steps 7–9 add them.
- **Stolen cookie is valid until expiry:** Mitigation: short expiry or sign-out-everywhere (not in scope).
- **SQLite write contention:** each login writes a row. Fine for a dev/student app; not for high concurrency.

**Architectural trade-offs**
- Server-side sessions cost one query per request; they buy immediate revocation.
- Dependencies (not middleware) keep auth explicit per route, at the cost of remembering to add `Depends(require_user)` to each new protected route. Mitigation: a checklist item in Section 18.

**Dependencies and limitations**
- No email service, so no password reset or verification.
- `Secure` cookie flag requires HTTPS; local dev runs on HTTP.

**Mitigations**
- Test coverage for the protected route list.
- A code comment on every protected route pointing to this spec.

## 17. Assumptions and Open Questions

### Explicit assumptions
- Single-tenant dev app on SQLite, one server process.
- Users manage only their own data; there is no sharing between users.
- Session lifetime is 7 days.
- Email is the login identifier; the `name` field is display-only.
- The staged plan in `CLAUDE.md` is respected: logout is Step 3, profile is Step 4. This spec covers both as part of end-to-end auth and does not implement expense CRUD.

### Decisions requiring your approval
1. **Scope of "end to end":** Should it include password reset and email verification (needs an email provider, which is not in the project), or stay within sessions and ownership as drafted?
2. **Session expiry:** Fixed 7-day expiry (drafted), or sliding expiry that renews on activity?
3. **Roles:** Are there any admin or other privileged roles? The draft assumes none.
4. **Login throttling:** Include in Phase 6, or skip?
5. **Logout method:** Keep `GET /logout` to match the existing placeholder, or change to `POST` with a form in the nav?
6. **Post-login redirect:** Should an anonymous user who hits `/profile` be returned to that page after login? The draft says no.
7. **Auto sign-in after registration:** Draft says no (redirect to login, as today). Confirm.
8. **Password length cap:** Add a maximum (for example 128 characters) to limit hashing cost?
9. **Step boundaries:** Should Phase 2–3 be merged with the existing "Step 3" and "Step 4" plan, or kept as a separate track?

## 18. Definition of Done

- All functional requirements in Section 4 implemented.
- Acceptance criteria in Section 15 satisfied.
- Tests in Section 14 written and passing with `pytest`.
- Linting and type checking pass (no linter is configured in the repo yet; this is a gap to note, not a blocker).
- Security requirements in Section 11 satisfied.
- Documentation updated: `CLAUDE.md` architecture section lists the `sessions` table and the auth dependencies.
- No unrelated functionality broken: register, public pages, and static assets still work.
- Each protected route has `Depends(require_user)` and a comment referencing this spec.
