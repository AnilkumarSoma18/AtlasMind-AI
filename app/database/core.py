"""Database, Graph, and Vector Store connection managers with resilient local fallbacks."""

import logging
import os
from typing import Optional

from neo4j import GraphDatabase
from qdrant_client import QdrantClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from utils.config_loader import get_setting

logger = logging.getLogger(__name__)

SQLITE_URL = "sqlite+aiosqlite:///./atlasmind.db"


def _normalize_pg_url(url: str) -> str:
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    return url


def _build_initial_db_url() -> str:
    pg_url = get_setting("POSTGRES_URL") or get_setting("DATABASE_URL")
    if pg_url:
        return _normalize_pg_url(pg_url)
    return SQLITE_URL


DB_URL: str = _build_initial_db_url()
engine: AsyncEngine = create_async_engine(DB_URL, echo=False)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
_active_db_mode: str = "PostgreSQL" if DB_URL.startswith("postgresql") else "SQLite"


async def init_database(base_metadata) -> str:
    """Verify configured DB connectivity; fall back to local SQLite if remote DB is unreachable."""
    global DB_URL, engine, async_session, _active_db_mode

    if DB_URL != SQLITE_URL:
        try:
            async with engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
                await conn.run_sync(base_metadata.create_all)
            _active_db_mode = "PostgreSQL"
            logger.info("Connected to PostgreSQL database.")
            return _active_db_mode
        except Exception as exc:
            logger.warning(
                "Configured PostgreSQL unavailable (%s). Falling back to local SQLite (%s).",
                exc,
                SQLITE_URL,
            )
            await engine.dispose()
            DB_URL = SQLITE_URL
            engine = create_async_engine(DB_URL, echo=False)
            async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(base_metadata.create_all)
    _active_db_mode = "SQLite (Local)"
    logger.info("Connected to local SQLite database.")
    return _active_db_mode


def get_active_db_mode() -> str:
    """Return human-readable active relational database mode."""
    return _active_db_mode


async def get_db():
    """FastAPI dependency yielding an async SQLAlchemy session."""
    async with async_session() as session:
        yield session


def get_neo4j_driver():
    """Return a Neo4j driver if reachable, or None when running without Neo4j."""
    uri = get_setting("NEO4J_URI", "bolt://localhost:7687")
    user = get_setting("NEO4J_USER", "neo4j")
    password = get_setting("NEO4J_PASSWORD", "atlas_password")
    try:
        driver = GraphDatabase.driver(uri, auth=(user, password))
        driver.verify_connectivity()
        return driver
    except Exception as exc:
        logger.warning("Neo4j unavailable (%s); using in-memory extraction mode.", exc)
        return None


_qdrant_client: Optional[QdrantClient] = None


def get_qdrant_client() -> QdrantClient:
    """Return a singleton QdrantClient shared across RAG and Memory services."""
    global _qdrant_client
    if _qdrant_client is None:
        qdrant_url = get_setting("QDRANT_URL")
        if qdrant_url:
            _qdrant_client = QdrantClient(url=qdrant_url)
        else:
            qdrant_path = get_setting("QDRANT_PATH", "local_qdrant")
            if qdrant_path == ":memory:":
                _qdrant_client = QdrantClient(":memory:")
            else:
                os.makedirs(qdrant_path, exist_ok=True)
                _qdrant_client = QdrantClient(path=qdrant_path)
    return _qdrant_client


def close_qdrant_client() -> None:
    """Close the singleton QdrantClient cleanly on shutdown."""
    global _qdrant_client
    if _qdrant_client is not None:
        try:
            _qdrant_client.close()
        except Exception:
            pass
        _qdrant_client = None


async def get_redis_client():
    """Optional Redis client placeholder for local environments."""
    return None
