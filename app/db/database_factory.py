from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine
from config import Settings


class BaseDatabaseAdapter(ABC):
    """Abstract base class for database adapters"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.engine: Optional[AsyncEngine] = None
    
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the database connection"""
        pass
    
    @abstractmethod 
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get a database session"""
        pass
    
    @abstractmethod
    async def create_tables(self) -> None:
        """Create database tables"""
        pass
    
    @abstractmethod
    async def close(self) -> None:
        """Close database connections"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check database health"""
        pass


class PostgreSQLAdapter(BaseDatabaseAdapter):
    """PostgreSQL database adapter"""
    
    async def initialize(self) -> None:
        from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
        
        self.engine = create_async_engine(
            self.settings.get_database_url(),
            echo=self.settings.debug,
            pool_pre_ping=True,
            pool_recycle=300,
        )
        
        self.session_factory = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
    
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        async with self.session_factory() as session:
            try:
                yield session
            finally:
                await session.close()
    
    async def create_tables(self) -> None:
        from app.db.models import Base
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    
    async def close(self) -> None:
        if self.engine:
            await self.engine.dispose()
    
    async def health_check(self) -> bool:
        try:
            async with self.engine.begin() as conn:
                await conn.execute("SELECT 1")
            return True
        except Exception:
            return False


class MySQLAdapter(BaseDatabaseAdapter):
    """MySQL database adapter"""
    
    async def initialize(self) -> None:
        from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
        
        # Convert URL to use aiomysql
        url = self.settings.get_database_url()
        if url.startswith("mysql://"):
            url = url.replace("mysql://", "mysql+aiomysql://")
        
        self.engine = create_async_engine(
            url,
            echo=self.settings.debug,
            pool_pre_ping=True,
            pool_recycle=300,
        )
        
        self.session_factory = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
    
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        async with self.session_factory() as session:
            try:
                yield session
            finally:
                await session.close()
    
    async def create_tables(self) -> None:
        from app.db.models import Base
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    
    async def close(self) -> None:
        if self.engine:
            await self.engine.dispose()
    
    async def health_check(self) -> bool:
        try:
            async with self.engine.begin() as conn:
                await conn.execute("SELECT 1")
            return True
        except Exception:
            return False


class SQLiteAdapter(BaseDatabaseAdapter):
    """SQLite database adapter"""
    
    async def initialize(self) -> None:
        from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
        import os
        
        # Ensure directory exists
        db_path = self.settings.sqlite_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        self.engine = create_async_engine(
            f"sqlite+aiosqlite:///{db_path}",
            echo=self.settings.debug,
        )
        
        self.session_factory = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
    
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        async with self.session_factory() as session:
            try:
                yield session
            finally:
                await session.close()
    
    async def create_tables(self) -> None:
        from app.db.models import Base
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    
    async def close(self) -> None:
        if self.engine:
            await self.engine.dispose()
    
    async def health_check(self) -> bool:
        try:
            async with self.engine.begin() as conn:
                await conn.execute("SELECT 1")
            return True
        except Exception:
            return False


class MongoDBAdapter(BaseDatabaseAdapter):
    """MongoDB database adapter (for non-relational operations)"""
    
    def __init__(self, settings: Settings):
        super().__init__(settings)
        self.client = None
        self.database = None
    
    async def initialize(self) -> None:
        from motor.motor_asyncio import AsyncIOMotorClient
        
        self.client = AsyncIOMotorClient(self.settings.get_database_url())
        self.database = self.client[self.settings.mongodb_database]
    
    async def get_session(self) -> AsyncGenerator[Any, None]:
        # Return the database instance
        yield self.database
    
    async def create_tables(self) -> None:
        # MongoDB doesn't require table creation
        # Create indexes if needed
        await self._create_indexes()
    
    async def _create_indexes(self) -> None:
        """Create necessary indexes for MongoDB collections"""
        try:
            # Create indexes for common collections
            await self.database.users.create_index("email", unique=True)
            await self.database.users.create_index("username", unique=True)
            await self.database.documents.create_index("user_id")
            await self.database.conversations.create_index("user_id")
            await self.database.chat_messages.create_index("conversation_id")
        except Exception as e:
            print(f"Error creating MongoDB indexes: {e}")
    
    async def close(self) -> None:
        if self.client:
            self.client.close()
    
    async def health_check(self) -> bool:
        try:
            await self.client.admin.command('ping')
            return True
        except Exception:
            return False


class DatabaseFactory:
    """Factory for creating database adapters"""
    
    _adapters = {
        "postgresql": PostgreSQLAdapter,
        "mysql": MySQLAdapter,
        "sqlite": SQLiteAdapter,
        "mongodb": MongoDBAdapter,
    }
    
    @classmethod
    def create_adapter(cls, settings: Settings) -> BaseDatabaseAdapter:
        """Create a database adapter based on configuration"""
        adapter_class = cls._adapters.get(settings.database_type)
        
        if not adapter_class:
            raise ValueError(f"Unsupported database type: {settings.database_type}")
        
        return adapter_class(settings)
    
    @classmethod
    def register_adapter(cls, db_type: str, adapter_class: type):
        """Register a custom database adapter"""
        cls._adapters[db_type] = adapter_class
