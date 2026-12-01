"""Server-rendered front end for pine.

Pages: / (home), /signup, /login, /account, /admin.
Session is an opaque token in an HttpOnly cookie; rows live in `sessions`.
"""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from starlette.datastructures import FormData

from . import users
from .config import settings
from .security import email_problem, password_problem

router = APIRouter(include_in_schema=False)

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
    return _render(request, "home.html", user=await _current_user(request))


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


@router.get("/admin", response_class=HTMLResponse)
async def admin(request: Request) -> HTMLResponse:
    return _render(request, "admin.html", user=await _current_user(request))
