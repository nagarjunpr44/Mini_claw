"""Database connection management with async support."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy import create_engine, event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool, QueuePool

from core.database.models import Base

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Manages database connection pool and session creation."""
    
    _instance: Optional['DatabaseConnection'] = None
    _async_engine: Optional[AsyncEngine] = None
    _sync_engine: Optional[object] = None
    _async_session_factory: Optional[async_sessionmaker] = None
    _sync_session_factory: Optional[sessionmaker] = None
    
    def __new__(cls):
        """Singleton pattern to ensure single connection pool."""
        if cls._instance is None:
            cls._instance = super(DatabaseConnection, cls).__new__(cls)
        return cls._instance
    
    def initialize(
        self,
        database_url: str,
        pool_size: int = 5,
        max_overflow: int = 10,
        pool_pre_ping: bool = True,
        echo: bool = False,
    ):
        """
        Initialize database connection pool.
        
        Args:
            database_url: Database connection URL (e.g., postgresql://user:pass@localhost/dbname)
            pool_size: Number of connections to keep in pool
            max_overflow: Max connections beyond pool_size
            pool_pre_ping: Test connection before using
            echo: Log SQL statements (for debugging)
        """
        if self._async_engine is not None:
            logger.info("Database already initialized")
            return
        
        logger.info(f"Initializing database connection: {self._mask_url(database_url)}")
        
        # For async operations, convert URL to async driver
        async_url = self._convert_to_async_url(database_url)
        
        # Determine pool class based on database type
        use_pool = "sqlite" not in database_url
        
        # Build engine kwargs based on database type
        engine_kwargs = {
            "echo": echo,
            "pool_pre_ping": pool_pre_ping,
        }
        
        if use_pool:
            engine_kwargs.update({
                "poolclass": QueuePool,
                "pool_size": pool_size,
                "max_overflow": max_overflow,
            })
        else:
            engine_kwargs["poolclass"] = NullPool
        
        # Create async engine
        self._async_engine = create_async_engine(async_url, **engine_kwargs)
        
        # Create async session factory
        self._async_session_factory = async_sessionmaker(
            bind=self._async_engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
        
        # Create sync engine for migrations and admin tasks with same conditional kwargs
        sync_engine_kwargs = {
            "echo": echo,
            "pool_pre_ping": pool_pre_ping,
        }
        
        if use_pool:
            sync_engine_kwargs.update({
                "poolclass": QueuePool,
                "pool_size": pool_size,
                "max_overflow": max_overflow,
            })
        else:
            sync_engine_kwargs["poolclass"] = NullPool
        
        # Convert async URL to sync version for sync engine
        sync_url = self._convert_to_sync_url(database_url)
        self._sync_engine = create_engine(sync_url, **sync_engine_kwargs)
        
        # Create sync session factory
        self._sync_session_factory = sessionmaker(
            bind=self._sync_engine,
            class_=Session,
            expire_on_commit=False,
        )
        
        logger.info("Database connection initialized successfully")
    
    def _convert_to_sync_url(self, url: str) -> str:
        """Convert async database URL to sync version."""
        if url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql://", 1)
        elif url.startswith("sqlite+aiosqlite://"):
            return url.replace("sqlite+aiosqlite://", "sqlite://", 1)
        elif url.startswith("mysql+aiomysql://"):
            return url.replace("mysql+aiomysql://", "mysql://", 1)
        else:
            # Already sync or unknown driver
            return url
    
    def _convert_to_async_url(self, url: str) -> str:
        """Convert synchronous database URL to async version."""
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif url.startswith("sqlite://"):
            return url.replace("sqlite://", "sqlite+aiosqlite://", 1)
        elif url.startswith("mysql://"):
            return url.replace("mysql://", "mysql+aiomysql://", 1)
        else:
            # Already async or unknown driver
            return url
    
    def _mask_url(self, url: str) -> str:
        """Mask password in database URL for logging."""
        try:
            if "@" in url and ":" in url:
                parts = url.split("@")
                before_at = parts[0]
                after_at = "@".join(parts[1:])
                if ":" in before_at:
                    protocol, credentials = before_at.rsplit("//", 1)
                    username = credentials.split(":")[0]
                    return f"{protocol}//{username}:****@{after_at}"
            return url
        except Exception:
            return "****"
    
    @asynccontextmanager
    async def get_async_session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        Get async database session with context manager.
        
        Usage:
            async with db_conn.get_async_session() as session:
                result = await session.execute(query)
        """
        if self._async_session_factory is None:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        
        async with self._async_session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception as e:
                await session.rollback()
                logger.error(f"Database transaction error: {e}")
                raise
            finally:
                await session.close()
    
    def get_sync_session(self) -> Session:
        """
        Get synchronous database session (for migrations, admin tasks).
        
        Usage:
            with db_conn.get_sync_session() as session:
                result = session.execute(query)
        """
        if self._sync_session_factory is None:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        
        return self._sync_session_factory()  # type: ignore
    
    async def create_tables(self):
        """Create all tables defined in models (async version)."""
        if self._async_engine is None:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        
        logger.info("Creating database tables...")
        async with self._async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created successfully")
    
    def create_tables_sync(self):
        """Create all tables defined in models (sync version for scripts)."""
        if self._sync_engine is None:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        
        logger.info("Creating database tables (sync)...")
        Base.metadata.create_all(self._sync_engine)
        logger.info("Database tables created successfully")
    
    async def drop_tables(self):
        """Drop all tables (async version - use with caution!)."""
        if self._async_engine is None:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        
        logger.warning("Dropping all database tables...")
        async with self._async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        logger.info("Database tables dropped")
    
    async def close(self):
        """Close database connection pool."""
        if self._async_engine:
            await self._async_engine.dispose()
            logger.info("Async database connection closed")
        
        if self._sync_engine:
            self._sync_engine.dispose()
            logger.info("Sync database connection closed")
        
        self._async_engine = None
        self._sync_engine = None
        self._async_session_factory = None
        self._sync_session_factory = None
    
    @property
    def is_initialized(self) -> bool:
        """Check if database connection is initialized."""
        return self._async_engine is not None


# Global database connection instance
_db_connection = DatabaseConnection()


def get_db_connection() -> DatabaseConnection:
    """Get global database connection instance."""
    return _db_connection


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Convenience function to get database session.
    
    Usage:
        async with get_db_session() as session:
            result = await session.execute(query)
    """
    async with _db_connection.get_async_session() as session:
        yield session
