import math
import re
import sqlite3
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import pass_context

from auth import hash_password, hash_token, new_session_token, verify_password
from database.db import (
    create_session,
    create_expense,
    create_user,
    delete_expired_sessions,
    delete_session,
    get_session_user,
    get_user_by_email,
    get_user_expenses,
    init_db,
)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8

# Session settings (see .claude/specs/authentication-authorization.md)
SESSION_COOKIE = "session"
SESSION_LIFETIME = timedelta(days=7)
_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"  # UTC, comparable with SQLite text timestamps

# Expenses
EXPENSE_CATEGORIES = ("Food", "Transport", "Bills", "Shopping", "Health", "Entertainment", "Other")
MAX_EXPENSE_AMOUNT = 1_000_000  # rupees
MAX_DESCRIPTION_LENGTH = 200
EXPENSE_LIST_LIMIT = 100
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Pages that show personal data must not be cached.
NO_STORE_HEADERS = {"Cache-Control": "private, no-store"}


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
# Expense helpers: dates, money, filtering, validation                #
# ------------------------------------------------------------------ #

def _parse_iso_date(value):
    """Return the date for a strict 'YYYY-MM-DD' string, or None. Rejects other formats such as '20261210'."""
    if not isinstance(value, str) or not ISO_DATE_RE.match(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _format_expense_date(iso_date):
    """'2026-12-10' -> '10 Dec 2026'. Day has no leading zero; %-d is not available on Windows."""
    parsed = _parse_iso_date(iso_date)
    if parsed is None:
        return iso_date
    return f"{parsed.day} {parsed.strftime('%b %Y')}"


def _format_rupees(cents):
    """Format a whole number of cents, e.g. 123450 -> '\u20b91,234.50'."""
    return f"₹{cents // 100:,}.{cents % 100:02d}"


def _parse_expense_filter(args):
    """Read start, end and category from the query string.

    Returns (filters, errors). filters holds the parsed values and the raw start and end text
    so the form can show what the user typed. errors is a list of messages; when it is not
    empty, the page must show unfiltered results.
    """
    raw_start = args.get("start", "")
    raw_end = args.get("end", "")
    categories = [c for c in args.getlist("category") if c in EXPENSE_CATEGORIES]
    filters = {"start": raw_start, "end": raw_end, "categories": categories}
    errors = []

    start = end = None
    if raw_start:
        start = _parse_iso_date(raw_start)
        if start is None:
            errors.append("Start date must be a valid date.")
    if raw_end:
        end = _parse_iso_date(raw_end)
        if end is None:
            errors.append("End date must be a valid date.")
    if not errors and start and end and start > end:
        errors.append("Start date must be on or before the end date.")

    filters["start_date"] = None if errors else start
    filters["end_date"] = None if errors else end
    return filters, errors


def _expense_filter_label(filters):
    """Short caption for the active filter, e.g. '10 Dec 2026 to 13 Dec 2026; Food, Bills'."""
    parts = []
    if filters["start_date"] or filters["end_date"]:
        start = _format_expense_date(filters["start_date"].isoformat()) if filters["start_date"] else "the start"
        end = _format_expense_date(filters["end_date"].isoformat()) if filters["end_date"] else "today"
        parts.append(f"{start} to {end}")
    if filters["categories"]:
        parts.append(", ".join(filters["categories"]))
    return "; ".join(parts)


def _date_presets(today, filters, errors):
    """Quick date ranges for the profile page, as a list of {label, url, active}.

    A preset keeps the selected categories and replaces both dates. Links are built only from
    computed dates and allow-listed categories, never from the raw start and end text.
    """
    ranges = (
        ("All time", None, None),
        ("This month", today.replace(day=1), today),
        ("Last 30 days", today - timedelta(days=29), today),
        ("This year", today.replace(month=1, day=1), today),
    )
    categories = [("category", c) for c in dict.fromkeys(filters["categories"])]
    applied = (filters["start_date"], filters["end_date"])
    presets = []
    found = False
    for label, start, end in ranges:
        params = [(key, value.isoformat()) for key, value in (("start", start), ("end", end)) if value]
        query = urlencode(params + categories)
        # Two presets can cover the same range (both start on 1 January); only the first is marked.
        active = not errors and not found and applied == (start, end)
        found = found or active
        presets.append({"label": label, "url": f"/profile?{query}" if query else "/profile", "active": active})
    return presets


def _active_filter_count(filters, errors):
    """Number of applied criteria: a date range counts as one, each distinct category as one."""
    if errors:
        return 0
    has_dates = bool(filters["start_date"] or filters["end_date"])
    return int(has_dates) + len(set(filters["categories"]))


def _expense_list_context(user_id, filters, errors):
    """Template values for the expense list on the profile page.

    With filter errors the whole filter is ignored, categories included. The form still shows
    what the user selected.
    """
    start_date = filters["start_date"]
    end_date = filters["end_date"]
    categories = [] if errors else filters["categories"]
    filter_active = bool(start_date or end_date or categories)

    result = get_user_expenses(
        user_id,
        start=start_date.isoformat() if start_date else None,
        end=end_date.isoformat() if end_date else None,
        categories=categories or None,
        limit=EXPENSE_LIST_LIMIT,
    )
    expenses = [
        {
            "date": _format_expense_date(row["date"]),
            "category": row["category"],
            "description": row["description"],
            "amount": _format_rupees(row["amount_cents"]),
        }
        for row in result["rows"]
    ]
    return {
        "categories": EXPENSE_CATEGORIES,
        "filter": filters,
        "filter_errors": errors,
        "filter_active": filter_active,
        "filter_label": _expense_filter_label(filters) if filter_active else "",
        "filter_count": _active_filter_count(filters, errors),
        "filter_open": filter_active or bool(errors),
        "date_presets": _date_presets(date.today(), filters, errors),
        "expenses": expenses,
        "expense_count": result["count"],
        "expense_total": _format_rupees(result["total_cents"]),
        "expense_limit": EXPENSE_LIST_LIMIT,
        "expenses_capped": result["count"] > len(expenses),
    }


def _validate_expense(amount, category, expense_date, description):
    """Return (values, None) with cleaned values, or (None, message) for the first problem."""
    try:
        amount_value = float(amount)
    except (TypeError, ValueError):
        return None, "Please enter an amount."
    if not math.isfinite(amount_value):
        return None, "Amount must be greater than zero."
    # Round before the range checks, so an amount such as 0.004 cannot become a stored zero.
    amount_cents = round(amount_value * 100)
    if amount_cents <= 0:
        return None, "Amount must be greater than zero."
    if amount_cents > MAX_EXPENSE_AMOUNT * 100:
        return None, f"Amount must be {MAX_EXPENSE_AMOUNT:,} or less."

    if category not in EXPENSE_CATEGORIES:
        return None, "Please choose a category from the list."

    parsed_date = _parse_iso_date(expense_date)
    if parsed_date is None:
        return None, "Please enter a valid date."
    if parsed_date > date.today():
        return None, "The date cannot be in the future."

    description = (description or "").strip()
    if len(description) > MAX_DESCRIPTION_LENGTH:
        return None, f"Description must be {MAX_DESCRIPTION_LENGTH} characters or fewer."

    values = {
        "amount_cents": amount_cents,
        "category": category,
        "date": parsed_date.isoformat(),
        "description": description,
    }
    return values, None


def _expense_form_response(request, values=None, error=None, status_code=200):
    today = date.today().isoformat()
    context = {
        "categories": EXPENSE_CATEGORIES,
        "values": values or {"amount": "", "category": "", "date": today, "description": ""},
        "error": error,
        "max_amount": MAX_EXPENSE_AMOUNT,
        "max_description": MAX_DESCRIPTION_LENGTH,
        "today": today,
    }
    return templates.TemplateResponse(
        request, "expense_add.html", context, status_code=status_code, headers=NO_STORE_HEADERS
    )


# ------------------------------------------------------------------ #
# Signed-in pages                                                     #
# ------------------------------------------------------------------ #

@app.get("/profile")
def profile(request: Request, user=Depends(require_user)):
    filters, filter_errors = _parse_expense_filter(request.query_params)
    # Only the session owner's row is used here; password_hash is deliberately not passed to the template.
    context = {
        "name": user["name"],
        "email": user["email"],
        "member_since": _format_member_since(user["created_at"]),
        "initials": _initials(user["name"]),
        **_expense_list_context(user["id"], filters, filter_errors),
    }
    return templates.TemplateResponse(request, "profile.html", context, headers=NO_STORE_HEADERS)


# Authorization contract for Steps 7-9 (see the spec, sections 4.6 and 8.6):
# every expense route requires a signed-in user, and every query on an expense
# must filter by BOTH the expense id and the current user's id. If the expense
# is missing or belongs to someone else, return 404, not 403.

@app.get("/expenses/add")
def add_expense(request: Request, user=Depends(require_user)):
    return _expense_form_response(request)


@app.post("/expenses/add")
def add_expense_submit(
    request: Request,
    user=Depends(require_user),
    amount: str = Form(""),
    category: str = Form(""),
    expense_date: str = Form("", alias="date"),
    description: str = Form(""),
):
    values, error = _validate_expense(amount, category, expense_date, description)
    if error is None:
        try:
            create_expense(
                user["id"], values["amount_cents"], values["category"], values["date"], values["description"]
            )
        except sqlite3.IntegrityError:
            error = "That expense could not be saved. Please check the values and try again."
        else:
            return RedirectResponse("/profile", status_code=303)

    # Keep what the user typed so they can correct it.
    typed = {"amount": amount, "category": category, "date": expense_date, "description": description}
    return _expense_form_response(request, typed, error, status_code=400)


# ------------------------------------------------------------------ #
# Protected placeholder routes — students will implement these        #
# ------------------------------------------------------------------ #

@app.get("/expenses/{id}/edit", dependencies=[Depends(require_user)])
def edit_expense(id: int):
    return PlainTextResponse("Edit expense — coming in Step 8")


@app.get("/expenses/{id}/delete", dependencies=[Depends(require_user)])
def delete_expense(id: int):
    return PlainTextResponse("Delete expense — coming in Step 9")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=5001, reload=True)
