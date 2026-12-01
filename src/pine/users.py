"""User + session persistence."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg

from .db import connection
from .security import hash_password, normalise_email


class EmailTaken(Exception):
    pass


async def create_user(email: str, password: str) -> dict[str, Any]:
    try:
        async with connection() as conn:
            row = await (
                await conn.execute(
                    "INSERT INTO users (email, password_hash) VALUES (%s, %s) "
                    "RETURNING id, email, created_at",
                    (normalise_email(email), hash_password(password)),
                )
            ).fetchone()
            await conn.commit()
    except psycopg.errors.UniqueViolation as exc:
        raise EmailTaken("that email already has an account") from exc
    assert row is not None
    return row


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


