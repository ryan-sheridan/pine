from __future__ import annotations

from typing import Any

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_request
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from .services import mcp as mcp_service
from .services import users as users_service
from .services.moodle import service as moodle_service
from .services.moodle.client import MoodleError

GUIDE = """\
# pine MCP guide

pine connects an AI agent to your Moodle account.

There is exactly one tool: **get_assignments**

- It takes no arguments.
- It returns every assignment for the authenticated user, each with:
  course (module) name, course shortname, assignment name, due date/time in
  UTC (ISO 8601), cutoff date/time, and a link to the assignment in Moodle.
- Results are sorted by due date. Assignments with no deadline come last.

Call `get_assignments` whenever the user asks about deadlines, submissions, or
what is due. All times are UTC.

If the tool fails because Moodle is not connected, ask the user to add their
Moodle URL and web service token on the pine account page.
"""

mcp = FastMCP("pine", instructions=GUIDE)


# every MCP request must carry an active pine API key as a bearer token
class PineKeyAuth:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        auth = Headers(scope=scope).get("authorization", "")
        if not auth.startswith("Bearer "):
            await _unauthorised("missing api key")(scope, receive, send)
            return

        key = auth.removeprefix("Bearer ").strip()
        row = await mcp_service.verify_key(key)
        user = await users_service.get_user(row["user_id"]) if row else None
        if user is None:
            await _unauthorised("invalid or inactive api key")(scope, receive, send)
            return

        scope.setdefault("state", {})["pine_user"] = user
        await self.app(scope, receive, send)


def _unauthorised(detail: str) -> JSONResponse:
    return JSONResponse(
        {"error": detail},
        status_code=401,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _current_user() -> dict[str, Any]:
    user = get_http_request().scope.get("state", {}).get("pine_user")
    if user is None:
        raise ToolError("not authenticated")
    return user


@mcp.tool
def get_agent_guide() -> str:
    return GUIDE


@mcp.tool
async def get_assignments() -> list[dict[str, Any]]:
    user = _current_user()
    if not user.get("moodle_url") or not user.get("moodle_wstoken"):
        raise ToolError(
            "no Moodle account connected - add your Moodle URL and web service "
            "token on the pine account page"
        )
    try:
        return await moodle_service.get_assignments(
            user["moodle_url"], user["moodle_wstoken"]
        )
    except MoodleError as exc:
        raise ToolError(str(exc)) from exc
