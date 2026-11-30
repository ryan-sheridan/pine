"""Simple server-rendered front end for pine.

Jinja2 templates, one small inline stylesheet in base.html, monospace -
same approach as the patkb web portal.

Pages: / (landing), /signup, /login, /admin.
Front end only: forms post nowhere real yet.
"""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(include_in_schema=False)

templates = Jinja2Templates(
    directory=Path(__file__).parent / "templates")


def _render(request: Request, name: str, **ctx) -> HTMLResponse:
    return templates.TemplateResponse(request, name, {"title": name, **ctx})


@router.get("/", response_class=HTMLResponse)
async def home(request: Request) -> HTMLResponse:
    return _render(request, "home.html", title="home")


@router.get("/signup", response_class=HTMLResponse)
async def signup(request: Request) -> HTMLResponse:
    return _render(request, "signup.html", title="sign up")


@router.get("/login", response_class=HTMLResponse)
async def login(request: Request) -> HTMLResponse:
    return _render(request, "login.html", title="log in")


@router.get("/admin", response_class=HTMLResponse)
async def admin(request: Request) -> HTMLResponse:
    return _render(request, "admin.html", title="admin")
