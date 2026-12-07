"""Server-rendered front end for pine.

Pages: / (home), /signup, /login, /logout, /account, /admin.
Session is an opaque token in an HttpOnly cookie; rows live in `sessions`.
"""

import time
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from starlette.datastructures import FormData

from . import users
from .config import settings
from .moodle import api as moodle_api
from .security import (
    email_problem,
    hash_password,
    password_problem,
    verify_password,
)

router = APIRouter(include_in_schema=False)

# user_id -> (fetched_at, info); simple in-memory cache, TTL 10 minutes.
MOODLE_TTL_SECONDS = 600
_moodle_cache: dict[int, tuple[float, dict]] = {}


async def _moodle_info(user: dict, refresh: bool) -> tuple[dict | None, str | None]:
    """Return cached Moodle info, fetching only when missing or stale."""
    now = time.time()
    if not refresh:
        cached = _moodle_cache.get(user["id"])
        if cached and now - cached[0] < MOODLE_TTL_SECONDS:
            return cached[1], None
    try:
        info = await moodle_api.get_user_info(
            user["moodle_url"], user["moodle_wstoken"]
        )
    except moodle_api.MoodleError as exc:
        return None, str(exc)
    _moodle_cache[user["id"]] = (now, info)
    return info, None


templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


def _render(
    request: Request,
    name: str,
    user: dict | None = None,
    error: str | None = None,
    message: str | None = None,
    **ctx,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        name,
        {"title": name, "user": user, "error": error, "message": message, **ctx},
    )


async def _current_user(request: Request) -> dict | None:
    token = request.cookies.get(settings.session_cookie, "")
    if not token:
        return None
    return await users.session_user(token)


def _set_session(response: Response, token: str) -> None:
    response.set_cookie(
        settings.session_cookie,
        token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.secure_cookies,
        path="/",
    )


def _form_str(form: FormData, key: str) -> str:
    value = form.get(key, "")
    return value if isinstance(value, str) else ""


@router.get("/", response_class=HTMLResponse)
async def home(request: Request) -> HTMLResponse:
    user = await _current_user(request)
    moodle = None
    moodle_error = None
    if user and user.get("moodle_url") and user.get("moodle_wstoken"):
        moodle, moodle_error = await _moodle_info(user, refresh=False)
    return _render(
        request, "home.html", user=user, moodle=moodle, moodle_error=moodle_error
    )


@router.get("/signup", response_class=HTMLResponse)
async def signup_form(request: Request) -> HTMLResponse:
    if await _current_user(request):
        return RedirectResponse("/", status_code=303)
    return _render(request, "signup.html")


@router.post("/signup", response_class=HTMLResponse)
async def signup(request: Request) -> HTMLResponse:
    form = await request.form()
    email = _form_str(form, "email")
    password = _form_str(form, "password")
    confirm = _form_str(form, "confirm")

    error = email_problem(email) or password_problem(password)
    if error is None and password != confirm:
        error = "passwords do not match"
    if error:
        return _render(request, "signup.html", error=error, email=email)

    try:
        user = await users.create_user(email, password)
    except users.EmailTaken as exc:
        return _render(request, "signup.html", error=str(exc), email=email)

    token = await users.start_session(user["id"], settings.session_ttl_hours)
    response = RedirectResponse("/", status_code=303)
    _set_session(response, token)
    return response


@router.get("/login", response_class=HTMLResponse)
async def login_form(request: Request) -> HTMLResponse:
    if await _current_user(request):
        return RedirectResponse("/", status_code=303)
    return _render(request, "login.html")


@router.post("/login", response_class=HTMLResponse)
async def login(request: Request) -> HTMLResponse:
    form = await request.form()
    email = _form_str(form, "email")
    password = _form_str(form, "password")

    user = await users.authenticate(email, password)
    if user is None:
        return _render(
            request, "login.html", error="wrong email or password", email=email
        )

    token = await users.start_session(user["id"], settings.session_ttl_hours)
    response = RedirectResponse("/", status_code=303)
    _set_session(response, token)
    return response


@router.post("/logout")
async def logout(request: Request) -> RedirectResponse:
    token = request.cookies.get(settings.session_cookie, "")
    if token:
        await users.end_session(token)
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie(settings.session_cookie, path="/")
    return response


@router.get("/account", response_class=HTMLResponse)
async def account_form(request: Request) -> HTMLResponse:
    user = await _current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    return _render(
        request,
        "account.html",
        user=user,
        member_since=user["created_at"].strftime("%d %b %Y"),
    )


@router.post("/account", response_class=HTMLResponse)
async def account_update(request: Request) -> HTMLResponse:
    user = await _current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)

    form = await request.form()
    email = _form_str(form, "email") or user["email"]
    current = _form_str(form, "current_password")
    new_password = _form_str(form, "new_password")
    confirm = _form_str(form, "confirm")
    moodle_url = _form_str(form, "moodle_url").strip()
    moodle_wstoken = _form_str(form, "moodle_wstoken").strip()

    def fail(message: str) -> HTMLResponse:
        return _render(
            request,
            "account.html",
            user=user,
            member_since=user["created_at"].strftime("%d %b %Y"),
            error=message,
            email=email,
        )

    stored = await users.password_hash_for(user["id"])
    if stored is None or not verify_password(current, stored):
        return fail("current password is incorrect")

    error = email_problem(email)
    if error:
        return fail(error)
    if new_password:
        error = password_problem(new_password)
        if error:
            return fail(error)
        if new_password != confirm:
            return fail("new passwords do not match")

    password_hash = hash_password(new_password) if new_password else stored
    try:
        updated = await users.update_user(
            user["id"], email, password_hash, moodle_url, moodle_wstoken
        )
    except users.EmailTaken as exc:
        return fail(str(exc))

    return _render(
        request,
        "account.html",
        user=updated,
        member_since=updated["created_at"].strftime("%d %b %Y"),
        message="account updated",
    )


@router.get("/admin", response_class=HTMLResponse)
async def admin(request: Request) -> HTMLResponse:
    return _render(request, "admin.html", user=await _current_user(request))
