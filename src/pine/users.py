"""User + session persistence."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg

from .db import connection
from .security import hash_password, normalise_email, verify_password


class EmailTaken(Exception):
    pass


def _clean(user: dict[str, Any] | None) -> dict[str, Any] | None:
    if user is None:
        return None
    return {k: v for k, v in user.items() if k != "password_hash"}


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


async def find_user(email: str) -> dict[str, Any] | None:
    async with connection() as conn:
        row = await (
            await conn.execute(
                "SELECT id, email, password_hash, created_at FROM users WHERE email = %s",
                (normalise_email(email),),
            )
        ).fetchone()
    return _clean(row)


async def authenticate(email: str, password: str) -> dict[str, Any] | None:
    async with connection() as conn:
        row = await (
            await conn.execute(
                "SELECT id, email, password_hash, created_at FROM users WHERE email = %s",
                (normalise_email(email),),
            )
        ).fetchone()
    if row is None or not verify_password(password, row["password_hash"]):
        return None
    return _clean(row)


async def update_user(
    user_id: int,
    email: str,
    password_hash: str,
    moodle_url: str,
    moodle_wstoken: str,
) -> dict[str, Any]:
    try:
        async with connection() as conn:
            row = await (
                await conn.execute(
                    "UPDATE users SET email = %s, password_hash = %s, "
                    "moodle_url = %s, moodle_wstoken = %s, updated_at = now() "
                    "WHERE id = %s RETURNING id, email, created_at, "
                    "moodle_url, moodle_wstoken",
                    (
                        normalise_email(email),
                        password_hash,
                        moodle_url,
                        moodle_wstoken,
                        user_id,
                    ),
                )
            ).fetchone()
            await conn.commit()
    except psycopg.errors.UniqueViolation as exc:
        raise EmailTaken("that email already has an account") from exc
    assert row is not None
    return row


async def password_hash_for(user_id: int) -> str | None:
    async with connection() as conn:
        row = await (
            await conn.execute(
                "SELECT password_hash FROM users WHERE id = %s", (user_id,)
            )
        ).fetchone()
    return row["password_hash"] if row else None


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
