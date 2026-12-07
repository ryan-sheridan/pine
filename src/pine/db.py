"""Postgres access for pine: one connection per unit of work, no ORM."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import psycopg
from psycopg.rows import dict_row

from .config import settings

SCHEMA = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id            BIGSERIAL PRIMARY KEY,
        email         TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sessions (
        token      TEXT PRIMARY KEY,
        user_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        expires_at TIMESTAMPTZ NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id)",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS moodle_url TEXT",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS moodle_wstoken TEXT",
]


@asynccontextmanager
async def connection() -> AsyncIterator[psycopg.AsyncConnection]:
    conn = await psycopg.AsyncConnection.connect(
        settings.database_url, row_factory=dict_row
    )
    try:
        yield conn
    finally:
        await conn.close()


async def init_db() -> None:
    async with connection() as conn:
        for statement in SCHEMA:
            await conn.execute(statement)
        await conn.commit()
