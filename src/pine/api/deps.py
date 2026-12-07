from __future__ import annotations

from typing import Any

from fastapi import Request

from ..config import settings
from ..services import sessions


# shared dependency
async def current_user(request: Request) -> dict[str, Any] | None:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return await sessions.session_user(auth.removeprefix("Bearer "))
    token = request.cookies.get(settings.session_cookie, "")
    if not token:
        return None
    return await sessions.session_user(token)
