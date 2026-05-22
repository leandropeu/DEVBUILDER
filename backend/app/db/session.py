from collections.abc import AsyncIterator
from urllib.parse import urlparse

import asyncpg
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.base import Base
from app.db import models as _models  # noqa: F401

engine = create_async_engine(settings.database_url, pool_pre_ping=True)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session:
        yield session


async def ensure_database_exists() -> None:
    if not settings.database_url.startswith("postgresql+asyncpg://"):
        return

    raw_url = settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
    parsed = urlparse(raw_url)
    db_name = parsed.path.lstrip("/")
    if not db_name:
        return

    admin_path = "/postgres"
    admin_url = parsed._replace(path=admin_path).geturl()
    conn = await asyncpg.connect(admin_url)
    try:
        exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", db_name)
        if not exists:
            safe_db_name = db_name.replace('"', '""')
            await conn.execute(f'CREATE DATABASE "{safe_db_name}"')
    finally:
        await conn.close()


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await _apply_lightweight_migrations(conn)


async def _apply_lightweight_migrations(conn) -> None:
    # Minimal compatibility layer for existing MVP databases.
    # It keeps startup simple until alembic is introduced.
    await conn.execute(text("ALTER TABLE ai_runs ADD COLUMN IF NOT EXISTS user_id INTEGER"))
    await conn.execute(text("ALTER TABLE ai_runs ADD COLUMN IF NOT EXISTS project_id INTEGER"))
    await conn.execute(text("ALTER TABLE sandbox_runs ADD COLUMN IF NOT EXISTS user_id INTEGER"))
    await conn.execute(text("ALTER TABLE sandbox_runs ADD COLUMN IF NOT EXISTS project_id INTEGER"))


async def close_db() -> None:
    await engine.dispose()
