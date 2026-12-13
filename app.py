import re
import sqlite3
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import pass_context

from auth import hash_password, hash_token, new_session_token, verify_password
from database.db import (
    create_session,
    create_user,
    delete_expired_sessions,
    delete_session,
    get_session_user,
    get_user_by_email,
    init_db,
)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8

# Session settings (see .claude/specs/authentication-authorization.md)
SESSION_COOKIE = "session"
SESSION_LIFETIME = timedelta(days=7)
_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"  # UTC, comparable with SQLite text timestamps


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ------------------------------------------------------------------ #
# Authentication helpers                                              #
# ------------------------------------------------------------------ #

def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime(_TIME_FORMAT)


class NotAuthenticated(Exception):
    """Raised by require_user when no valid session exists."""


@app.exception_handler(NotAuthenticated)
def _redirect_anonymous(request: Request, exc: NotAuthenticated):
    return RedirectResponse("/login", status_code=303)


def get_current_user(request: Request):
    """Return the user row for a valid, unexpired session cookie, or None."""
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    return get_session_user(hash_token(token), _utc_now())


def require_user(request: Request):
    """FastAPI dependency: the signed-in user, or a redirect to /login."""
    user = get_current_user(request)
    if user is None:
        raise NotAuthenticated()
    return user


def _format_member_since(created_at):
    """Turn the stored UTC 'YYYY-MM-DD HH:MM:SS' text into '13 December 2026'. Returns 'Unknown' if unparseable."""
    try:
        dt = datetime.strptime(created_at, _TIME_FORMAT)
    except (TypeError, ValueError):
        return "Unknown"
    # %-d is not available on Windows, so the day is formatted directly.
    return f"{dt.day} {dt.strftime('%B %Y')}"


def _initials(name):
    """Return up to two uppercase initials for an avatar: 'Aarav Sharma' -> 'AS', '' -> '?'."""
    parts = (name or "").split()
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][0].upper()
    return (parts[0][0] + parts[-1][0]).upper()


# ------------------------------------------------------------------ #
# Template helpers (keep the Flask-style url_for() used in templates) #
# ------------------------------------------------------------------ #

@pass_context
def url_for(context, name, **params):
    request = context["request"]
    if name == "static" and "filename" in params:
        params["path"] = params.pop("filename")
    return request.url_for(name, **params).path


@pass_context
def current_user(context):
    """Signed-in user for the current request, or None. Used by base.html."""
    return get_current_user(context["request"])


templates.env.globals["url_for"] = url_for
templates.env.globals["current_user"] = current_user
templates.env.globals["current_year"] = date.today().year


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.get("/")
def landing(request: Request):
    return templates.TemplateResponse(request, "landing.html")


@app.get("/register")
def register(request: Request):
    if get_current_user(request):
        return RedirectResponse("/profile", status_code=303)
    return templates.TemplateResponse(request, "register.html")


@app.post("/register")
def register_submit(
    request: Request,
    name: str = Form(""),
    email: str = Form(""),
    password: str = Form(""),
):
    if get_current_user(request):
        return RedirectResponse("/profile", status_code=303)

    name = name.strip()
    email = email.strip().lower()

    error = None
    if not name:
        error = "Please enter your full name."
    elif not EMAIL_RE.match(email):
        error = "Please enter a valid email address."
    elif len(password) < MIN_PASSWORD_LENGTH:
        error = f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    elif get_user_by_email(email) is not None:
        error = "An account with this email already exists."

    if error is None:
        try:
            create_user(name, email, hash_password(password))
        except sqlite3.IntegrityError:
            error = "An account with this email already exists."
        else:
            return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse(
        request,
        "register.html",
        {"error": error, "name": name, "email": email},
        status_code=400,
    )


@app.get("/login")
def login(request: Request):
    if get_current_user(request):
        return RedirectResponse("/profile", status_code=303)
    return templates.TemplateResponse(request, "login.html")


@app.post("/login")
def login_submit(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
):
    email = email.strip().lower()
    user = get_user_by_email(email)

    if user is None or not verify_password(password, user["password_hash"]):
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": "Invalid email or password.", "email": email},
            status_code=401,
        )

    # Session fixation defence: retire any session the browser presented before.
    old_token = request.cookies.get(SESSION_COOKIE)
    if old_token:
        delete_session(hash_token(old_token))
    delete_expired_sessions(_utc_now())

    token = new_session_token()
    expires_at = (datetime.now(timezone.utc) + SESSION_LIFETIME).strftime(_TIME_FORMAT)
    create_session(user["id"], hash_token(token), expires_at)

    response = RedirectResponse("/profile", status_code=303)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True,
        samesite="lax",
        path="/",
    )
    return response


@app.get("/logout")
def logout(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        delete_session(hash_token(token))

    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax")
    return response


@app.get("/terms")
def terms(request: Request):
    return templates.TemplateResponse(request, "terms.html")


@app.get("/privacy")
def privacy(request: Request):
    return templates.TemplateResponse(request, "privacy.html")


# ------------------------------------------------------------------ #
# Protected placeholder routes — students will implement these        #
# ------------------------------------------------------------------ #

@app.get("/profile")
def profile(request: Request, user=Depends(require_user)):
    # Only the session owner's row is used here; password_hash is deliberately not passed to the template.
    context = {
        "name": user["name"],
        "email": user["email"],
        "member_since": _format_member_since(user["created_at"]),
        "initials": _initials(user["name"]),
    }
    return templates.TemplateResponse(
        request,
        "profile.html",
        context,
        headers={"Cache-Control": "private, no-store"},
    )


# Authorization contract for Steps 7–9 (see the spec, sections 4.6 and 8.6):
# every expense route requires a signed-in user, and every query on an expense
# must filter by BOTH the expense id and the current user's id. If the expense
# is missing or belongs to someone else, return 404, not 403.

@app.get("/expenses/add", dependencies=[Depends(require_user)])
def add_expense():
    return PlainTextResponse("Add expense — coming in Step 7")


@app.get("/expenses/{id}/edit", dependencies=[Depends(require_user)])
def edit_expense(id: int):
    return PlainTextResponse("Edit expense — coming in Step 8")


@app.get("/expenses/{id}/delete", dependencies=[Depends(require_user)])
def delete_expense(id: int):
    return PlainTextResponse("Delete expense — coming in Step 9")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=5001, reload=True)
