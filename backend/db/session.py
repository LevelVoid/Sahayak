from __future__ import annotations

import asyncio

import asyncpg
from pgvector.asyncpg import register_vector

from config import get_settings

_pool: asyncpg.Pool | None = None


def _normalize_dsn(database_url: str) -> str:
    """Convert SQLAlchemy-style asyncpg DSNs to raw asyncpg PostgreSQL URIs."""
    if database_url.startswith("postgresql+asyncpg://"):
        return "postgresql://" + database_url.removeprefix("postgresql+asyncpg://")
    return database_url


async def get_db_pool() -> asyncpg.Pool:
    """Return a singleton asyncpg pool with pgvector codec registered on every connection."""
    global _pool
    if _pool is None:
        settings = get_settings()
        dsn = _normalize_dsn(settings.database_url)
        _pool = await asyncpg.create_pool(
            dsn=dsn,
            min_size=2,
            max_size=10,
            init=register_vector,
        )
    return _pool


async def close_db_pool() -> None:
    """Close and reset the singleton asyncpg connection pool."""
    global _pool
    if _pool is not None:
        pool = _pool
        _pool = None
        try:
            await asyncio.wait_for(pool.close(), timeout=5.0)
        except TimeoutError:
            pool.terminate()
