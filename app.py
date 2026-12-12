import re
import sqlite3
from contextlib import asynccontextmanager
from datetime import date

from fastapi import FastAPI, Form, Request
from fastapi.responses import PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import pass_context

from auth import hash_password, verify_password
from database.db import create_user, get_user_by_email, init_db

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ------------------------------------------------------------------ #
# Template helpers (keep the Flask-style url_for() used in templates) #
# ------------------------------------------------------------------ #

@pass_context
def url_for(context, name, **params):
    request = context["request"]
    if name == "static" and "filename" in params:
        params["path"] = params.pop("filename")
    return request.url_for(name, **params).path


templates.env.globals["url_for"] = url_for
templates.env.globals["current_year"] = date.today().year


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.get("/")
def landing(request: Request):
    return templates.TemplateResponse(request, "landing.html")


@app.get("/register")
def register(request: Request):
    return templates.TemplateResponse(request, "register.html")


@app.post("/register")
def register_submit(
    request: Request,
    name: str = Form(""),
    email: str = Form(""),
    password: str = Form(""),
):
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

    # Session handling is not built yet (logout is Step 3), so there is nothing to set here.
    return RedirectResponse("/profile", status_code=303)


@app.get("/terms")
def terms(request: Request):
    return templates.TemplateResponse(request, "terms.html")


@app.get("/privacy")
def privacy(request: Request):
    return templates.TemplateResponse(request, "privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.get("/logout")
def logout():
    return PlainTextResponse("Logout — coming in Step 3")


@app.get("/profile")
def profile():
    return PlainTextResponse("Profile page — coming in Step 4")


@app.get("/expenses/add")
def add_expense():
    return PlainTextResponse("Add expense — coming in Step 7")


@app.get("/expenses/{id}/edit")
def edit_expense(id: int):
    return PlainTextResponse("Edit expense — coming in Step 8")


@app.get("/expenses/{id}/delete")
def delete_expense(id: int):
    return PlainTextResponse("Delete expense — coming in Step 9")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=5001, reload=True)
