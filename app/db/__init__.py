from .database_factory import (
    BaseDatabaseAdapter, 
    PostgreSQLAdapter, 
    MySQLAdapter, 
    SQLiteAdapter, 
    MongoDBAdapter,
    DatabaseFactory
)
from .models import Base, User, Document, DocumentChunk, Conversation, ChatMessage, UserSession

__all__ = [
    # Database Adapters
    "BaseDatabaseAdapter",
    "PostgreSQLAdapter", 
    "MySQLAdapter",
    "SQLiteAdapter",
    "MongoDBAdapter",
    "DatabaseFactory",
    
    # Models
    "Base",
    "User",
    "Document",
    "DocumentChunk",
    "Conversation",
    "ChatMessage",
    "UserSession",
]


# Legacy compatibility functions
async def get_database_session():
    """Legacy function for backward compatibility"""
    from app.dependencies import get_database_session as new_get_session
    return new_get_session()


async def init_database():
    """Legacy function for backward compatibility"""
    from app.dependencies import get_container
    container = get_container()
    await container.init_resources()


async def close_database():
    """Legacy function for backward compatibility"""
    from app.dependencies import get_container
    container = get_container()
    await container.shutdown_resources()
