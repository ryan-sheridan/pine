import hmac
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from starlette.datastructures import FormData

from .api.deps import current_user
from .config import settings
from .security import new_csrf_token
from .services import mcp as mcp_service
from .services import sessions as sessions_service
from .services import users as users_service
from .services.moodle import service as moodle_service

router = APIRouter(include_in_schema=False)

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

# Pages: / (home), /signup, /login, /logout, /account, /keys, /admin.


def _render(
    request: Request,
    name: str,
    user: dict[str, Any] | None = None,
    error: str | None = None,
    message: str | None = None,
    **ctx,
) -> HTMLResponse:
    csrf_token = request.cookies.get(settings.csrf_cookie) or new_csrf_token()
    response = templates.TemplateResponse(
        request,
        name,
        {
            "title": name,
            "user": user,
            "error": error,
            "message": message,
            "csrf_token": csrf_token,
            **ctx,
        },
    )
    response.set_cookie(
        settings.csrf_cookie,
        csrf_token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.secure_cookies,
        path="/",
    )
    return response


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


# double submit: the cookie and the hidden form field must match
def _csrf_ok(request: Request, form: FormData) -> bool:
    cookie = request.cookies.get(settings.csrf_cookie, "")
    submitted = _form_str(form, "csrf_token")
    return bool(cookie) and hmac.compare_digest(cookie, submitted)


def _csrf_fail() -> HTMLResponse:
    return HTMLResponse("invalid or missing csrf token", status_code=403)


@router.get("/", response_class=HTMLResponse)
async def home(request: Request) -> HTMLResponse:
    user = await current_user(request)
    moodle = None
    moodle_error = None
    if user and user.get("moodle_url") and user.get("moodle_wstoken"):
        moodle, moodle_error = await moodle_service.cached_user_info(user)
    return _render(
        request, "home.html", user=user, moodle=moodle, moodle_error=moodle_error
    )


@router.get("/signup", response_class=HTMLResponse)
async def signup_form(request: Request) -> Response:
    if await current_user(request):
        return RedirectResponse("/", status_code=303)
    return _render(request, "signup.html")


@router.post("/signup", response_class=HTMLResponse)
async def signup(request: Request) -> Response:
    form = await request.form()
    if not _csrf_ok(request, form):
        return _csrf_fail()
    email = _form_str(form, "email")
    password = _form_str(form, "password")
    confirm = _form_str(form, "confirm")

    if password != confirm:
        return _render(
            request, "signup.html", error="passwords do not match", email=email
        )

    try:
        user = await users_service.create_user(email, password)
    except ValueError as exc:
        return _render(request, "signup.html", error=str(exc), email=email)
    except users_service.EmailTaken as exc:
        return _render(request, "signup.html", error=str(exc), email=email)

    token = await sessions_service.start_session(user["id"], settings.session_ttl_hours)
    response = RedirectResponse("/", status_code=303)
    _set_session(response, token)
    return response


@router.get("/login", response_class=HTMLResponse)
async def login_form(request: Request) -> Response:
    if await current_user(request):
        return RedirectResponse("/", status_code=303)
    return _render(request, "login.html")


@router.post("/login", response_class=HTMLResponse)
async def login(request: Request) -> Response:
    form = await request.form()
    if not _csrf_ok(request, form):
        return _csrf_fail()
    email = _form_str(form, "email")
    password = _form_str(form, "password")

    user = await users_service.authenticate(email, password)
    if user is None:
        return _render(
            request, "login.html", error="wrong email or password", email=email
        )

    token = await sessions_service.start_session(user["id"], settings.session_ttl_hours)
    response = RedirectResponse("/", status_code=303)
    _set_session(response, token)
    return response


@router.post("/logout")
async def logout(request: Request) -> Response:
    form = await request.form()
    if not _csrf_ok(request, form):
        return _csrf_fail()
    token = request.cookies.get(settings.session_cookie, "")
    if token:
        await sessions_service.end_session(token)
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie(settings.session_cookie, path="/")
    return response


@router.get("/account", response_class=HTMLResponse)
async def account_form(request: Request) -> Response:
    user = await current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    return _render(
        request,
        "account.html",
        user=user,
        member_since=user["created_at"].strftime("%d %b %Y"),
        moodle_connected=bool(user.get("moodle_wstoken")),
    )


# TODO: cleaner account update section, bit hacky taking user["email"]
@router.post("/account", response_class=HTMLResponse)
async def account_update(request: Request) -> Response:
    user = await current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)

    form = await request.form()
    if not _csrf_ok(request, form):
        return _csrf_fail()
    email = _form_str(form, "email") or user["email"]
    current = _form_str(form, "current_password")
    new_password = _form_str(form, "new_password")
    confirm = _form_str(form, "confirm")
    moodle_url = _form_str(form, "moodle_url").strip()
    moodle_wstoken = _form_str(form, "moodle_wstoken").strip()
    moodle_disconnect = _form_str(form, "moodle_disconnect") == "1"

    def fail(message: str) -> HTMLResponse:
        return _render(
            request,
            "account.html",
            user=user,
            member_since=user["created_at"].strftime("%d %b %Y"),
            error=message,
            email=email,
            moodle_connected=bool(user.get("moodle_wstoken")),
        )

    updated, error = await users_service.update_account(
        user,
        email,
        current,
        new_password,
        confirm,
        moodle_url,
        moodle_wstoken,
        moodle_disconnect,
    )
    if error:
        return fail(error)
    assert updated is not None

    return _render(
        request,
        "account.html",
        user=updated,
        member_since=updated["created_at"].strftime("%d %b %Y"),
        message="account updated",
        moodle_connected=bool(updated.get("moodle_wstoken")),
    )


@router.get("/admin", response_class=HTMLResponse)
async def admin(request: Request) -> HTMLResponse:
    return _render(request, "admin.html", user=await current_user(request))


def _key_view(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "key": row["key_hint"],
        "name": row["name"] or "—",
        "created": row["created_at"].strftime("%d %b %Y"),
        "last_used": (
            row["last_used_at"].strftime("%d %b %Y %H:%M")
            if row["last_used_at"]
            else None
        ),
        "active": row["active"],
    }


@router.get("/keys", response_class=HTMLResponse)
async def mcp_page(request: Request) -> Response:
    user = await current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    keys = await mcp_service.list_keys(user["id"])
    return _render(
        request,
        "mcp.html",
        user=user,
        keys=[_key_view(k) for k in keys],
        mcp_url=f"{str(request.base_url).rstrip('/')}/mcp",
    )


@router.post("/keys", response_class=HTMLResponse)
async def mcp_create_key(request: Request) -> Response:
    user = await current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    form = await request.form()
    if not _csrf_ok(request, form):
        return _csrf_fail()
    _row, raw = await mcp_service.create_key(user["id"], _form_str(form, "name"))
    keys = await mcp_service.list_keys(user["id"])
    return _render(
        request,
        "mcp.html",
        user=user,
        keys=[_key_view(k) for k in keys],
        new_key=raw,
        mcp_url=f"{str(request.base_url).rstrip('/')}/mcp",
    )


@router.post("/keys/{key_id}/toggle")
async def mcp_toggle_key(request: Request, key_id: int) -> Response:
    user = await current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    form = await request.form()
    if not _csrf_ok(request, form):
        return _csrf_fail()
    await mcp_service.toggle_key(user["id"], key_id)
    return RedirectResponse("/keys", status_code=303)


@router.post("/keys/{key_id}/delete")
async def mcp_delete_key(request: Request, key_id: int) -> Response:
    user = await current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    form = await request.form()
    if not _csrf_ok(request, form):
        return _csrf_fail()
    await mcp_service.delete_key(user["id"], key_id)
    return RedirectResponse("/keys", status_code=303)
