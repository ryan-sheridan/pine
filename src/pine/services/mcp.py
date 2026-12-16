from __future__ import annotations

import hashlib
import secrets
from typing import Any

from ..db import connection

# authenticated users can manage active/inactive mcp sessions
# inspired by litterally every api as a service ever

# mcp api keys are high entropy so a plain sha256 is fine, unlike passwords
KEY_PREFIX = "pine_"


def _hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def _hint(raw: str) -> str:
    return f"{raw[:9]}…"


# create a key, the raw value is only available to the caller once
async def create_key(user_id: int, name: str) -> tuple[dict[str, Any], str]:
    raw = KEY_PREFIX + secrets.token_urlsafe(32)
    async with connection() as conn:
        row = await (
            await conn.execute(
                "INSERT INTO mcp_keys (user_id, key_hash, key_hint, name) "
                "VALUES (%s, %s, %s, %s) "
                "RETURNING id, name, key_hint, created_at, last_used_at, active",
                (user_id, _hash(raw), _hint(raw), name.strip()),
            )
        ).fetchone()
        await conn.commit()
    assert row is not None
    return row, raw


async def list_keys(user_id: int) -> list[dict[str, Any]]:
    async with connection() as conn:
        rows = await (
            await conn.execute(
                "SELECT id, name, key_hint, created_at, last_used_at, active "
                "FROM mcp_keys WHERE user_id = %s ORDER BY created_at DESC",
                (user_id,),
            )
        ).fetchall()
    return rows


# flip active/deactive, scoped to the owner; returns the updated row or None
async def toggle_key(user_id: int, key_id: int) -> dict[str, Any] | None:
    async with connection() as conn:
        row = await (
            await conn.execute(
                "UPDATE mcp_keys SET active = NOT active "
                "WHERE id = %s AND user_id = %s "
                "RETURNING id, name, key_hint, created_at, last_used_at, active",
                (key_id, user_id),
            )
        ).fetchone()
        await conn.commit()
    return row


# permanently remove a key, scoped to the owner
async def delete_key(user_id: int, key_id: int) -> bool:
    async with connection() as conn:
        row = await (
            await conn.execute(
                "DELETE FROM mcp_keys WHERE id = %s AND user_id = %s RETURNING id",
                (key_id, user_id),
            )
        ).fetchone()
        await conn.commit()
    return row is not None


# resolve a raw key to its owner and record usage; used by the MCP endpoint later
async def verify_key(raw: str) -> dict[str, Any] | None:
    if not raw.startswith(KEY_PREFIX):
        return None
    async with connection() as conn:
        row = await (
            await conn.execute(
                "UPDATE mcp_keys SET last_used_at = now() "
                "WHERE key_hash = %s AND active RETURNING id, user_id",
                (_hash(raw),),
            )
        ).fetchone()
        await conn.commit()
    return row
