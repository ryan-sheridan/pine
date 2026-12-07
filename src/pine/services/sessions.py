from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from ..db import connection

# basic session management


async def start_session(user_id: int, ttl_hours: int) -> str:
    token = secrets.token_urlsafe(32)
    expires = datetime.now(UTC) + timedelta(hours=ttl_hours)
    async with connection() as conn:
        await conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (%s, %s, %s)",
            (token, user_id, expires),
        )
        await conn.commit()
    return token


async def session_user(token: str) -> dict[str, Any] | None:
    async with connection() as conn:
        row = await (
            await conn.execute(
                "SELECT u.id, u.email, u.created_at, "
                "u.moodle_url, u.moodle_wstoken FROM sessions s "
                "JOIN users u ON u.id = s.user_id "
                "WHERE s.token = %s AND s.expires_at > now()",
                (token,),
            )
        ).fetchone()
    return row


async def end_session(token: str) -> None:
    async with connection() as conn:
        await conn.execute("DELETE FROM sessions WHERE token = %s", (token,))
        await conn.commit()
