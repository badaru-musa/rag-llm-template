from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine
from sqlalchemy.orm import declarative_base
from sqlalchemy import MetaData
from config import settings
from app.db.database_factory import DatabaseFactory

# Create base class for models
Base = declarative_base()

# Naming convention for constraints
convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s"
}

Base.metadata = MetaData(naming_convention=convention)

# Global database adapter instance (initialized in dependencies.py)
_database_adapter = None


def get_database_adapter():
    """Get the current database adapter"""
    global _database_adapter
    if _database_adapter is None:
        _database_adapter = DatabaseFactory.create_adapter(settings)
    return _database_adapter


async def get_database_session():
    """Get database session - uses the configured adapter"""
    adapter = get_database_adapter()
    async for session in adapter.get_session():
        yield session


async def init_database():
    """Initialize database tables - uses the configured adapter"""
    adapter = get_database_adapter()
    await adapter.initialize()
    await adapter.create_tables()


async def close_database():
    """Close database connections - uses the configured adapter"""
    adapter = get_database_adapter()
    await adapter.close()


async def health_check_database():
    """Check database health"""
    adapter = get_database_adapter()
    return await adapter.health_check()


# Legacy compatibility - these will be created by the adapters
engine = None
AsyncSessionLocal = None


async def _setup_legacy_globals():
    """Setup legacy global variables for backward compatibility"""
    global engine, AsyncSessionLocal
    adapter = get_database_adapter()
    await adapter.initialize()
    engine = adapter.engine
    if hasattr(adapter, 'session_factory'):
        AsyncSessionLocal = adapter.session_factory
