from __future__ import annotations

from typing import Any

import psycopg

from ..db import connection
from ..security import (
    email_problem,
    hash_password,
    normalise_email,
    password_problem,
    verify_password,
)


class EmailTaken(Exception):
    pass


def _clean(user: dict[str, Any] | None) -> dict[str, Any] | None:
    if user is None:
        return None
    return {
        k: v for k, v in user.items() if k != "password_hash"
    }  # dont return password hashes


# given email and password create and return a fresh account
async def create_user(email: str, password: str) -> dict[str, Any]:
    error = email_problem(email) or password_problem(password)
    if error:
        raise ValueError(error)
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


# find user via email
async def find_user(email: str) -> dict[str, Any] | None:
    async with connection() as conn:
        row = await (
            await conn.execute(
                "SELECT id, email, password_hash, created_at FROM users WHERE email = %s",
                (normalise_email(email),),
            )
        ).fetchone()
    return _clean(row)


# find user via id, used by the mcp key auth path
async def get_user(user_id: int) -> dict[str, Any] | None:
    async with connection() as conn:
        row = await (
            await conn.execute(
                "SELECT id, email, created_at, moodle_url, moodle_wstoken "
                "FROM users WHERE id = %s",
                (user_id,),
            )
        ).fetchone()
    return _clean(row)


# auth user via email + password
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


# update account information
async def update_account(
    user: dict[str, Any],
    email: str,
    current_password: str,
    new_password: str,
    confirm: str,
    moodle_url: str,
    moodle_wstoken: str,
    moodle_disconnect: bool = False,
) -> tuple[dict[str, Any] | None, str | None]:

    # returns (updated_user, error) validates and applys an account update
    async def stored_hash() -> str | None:
        async with connection() as conn:
            row = await (
                await conn.execute(
                    "SELECT password_hash FROM users WHERE id = %s", (user["id"],)
                )
            ).fetchone()
        return row["password_hash"] if row else None

    # validate
    stored = await stored_hash()
    if stored is None or not verify_password(current_password, stored):
        return None, "current password is incorrect"

    error = email_problem(email)
    if error:
        return None, error
    if new_password:
        error = password_problem(new_password)
        if error:
            return None, error
        if new_password != confirm:
            return None, "new passwords do not match"

    # a blank token keeps the stored one, clearing the url or disconnecting drops it
    if moodle_disconnect:
        moodle_url = ""
        moodle_wstoken = ""
    else:
        moodle_url = moodle_url.strip()
        moodle_wstoken = moodle_wstoken.strip() or (user.get("moodle_wstoken") or "")
        if not moodle_url:
            moodle_wstoken = ""

    password_hash = hash_password(new_password) if new_password else stored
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
                        moodle_url or None,
                        moodle_wstoken or None,
                        user["id"],
                    ),
                )
            ).fetchone()
            await conn.commit()
    except psycopg.errors.UniqueViolation as exc:
        raise EmailTaken("that email already has an account") from exc
    assert row is not None
    return row, None
