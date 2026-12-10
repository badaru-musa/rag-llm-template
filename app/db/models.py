"""
Enhanced Database Models for RAG LLM Template v2.0
SQLAlchemy models compatible with multiple database backends
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Float, JSON, LargeBinary
from sqlalchemy import event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, backref
from sqlalchemy.dialects import postgresql, mysql, sqlite
from sqlalchemy.sql import func
from datetime import datetime
from typing import Dict, Any

from app.enums import UserRole, DocumentStatus, FileType, ChatRole

# Base class for all models
Base = declarative_base()


@event.listens_for(Base, "init", propagate=True)
def _reject_metadata_keyword(target, args, kwargs):
    """Reject the keyword "metadata" in a model constructor.

    The JSON attribute is "meta". Without this check, SQLAlchemy accepts
    metadata=... with no error and does not store the value.
    """
    if "metadata" in kwargs:
        raise TypeError(
            f'{type(target).__name__}() got the keyword "metadata". Use "meta".'
        )


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps"""
    created_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )


class User(Base, TimestampMixin):
    """User model"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(100), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    
    # Use String enum for compatibility across databases
    role = Column(String(20), default=UserRole.USER.value, nullable=False)
    
    is_active = Column(Boolean, default=True, nullable=False)
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # Metadata for additional user information
    # The attribute is "meta" because SQLAlchemy reserves "metadata". The column keeps the name "metadata".
    meta = Column("metadata", JSON, default={}, nullable=True)
    
    # Relationships
    documents = relationship("Document", back_populates="user", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    user_sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"


class Document(Base, TimestampMixin):
    """Document model"""
    __tablename__ = "documents"
    
    id = Column(String(36), primary_key=True, index=True)  # UUID
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    
    # File information
    file_type = Column(String(10), nullable=False)  # FileType enum value
    file_path = Column(String(500), nullable=True)
    file_size = Column(Integer, nullable=True)
    file_hash = Column(String(64), nullable=True, index=True)  # SHA-256 hash
    
    # Processing information
    status = Column(String(20), default=DocumentStatus.PENDING.value, nullable=False, index=True)
    processing_error = Column(Text, nullable=True)
    
    # Content and chunking information
    content_preview = Column(Text, nullable=True)  # First 1000 chars
    chunk_count = Column(Integer, default=0, nullable=False)
    embedding_dimension = Column(Integer, nullable=True)
    
    # Processing metadata
    # The attribute is "meta" because SQLAlchemy reserves "metadata". The column keeps the name "metadata".
    meta = Column("metadata", JSON, default={}, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Document(id='{self.id}', title='{self.title}', status='{self.status}')>"


class DocumentChunk(Base, TimestampMixin):
    """Document chunk model for vector storage metadata"""
    __tablename__ = "document_chunks"
    
    id = Column(String(36), primary_key=True, index=True)  # UUID
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False, index=True)
    
    # Chunk information
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=True, index=True)  # SHA-256 hash
    
    # Position information
    start_position = Column(Integer, nullable=True)
    end_position = Column(Integer, nullable=True)
    
    # Vector information (for reference, actual vectors stored in vector DB)
    embedding_model = Column(String(100), nullable=True)
    embedding_dimension = Column(Integer, nullable=True)
    
    # Chunk metadata
    # The attribute is "meta" because SQLAlchemy reserves "metadata". The column keeps the name "metadata".
    meta = Column("metadata", JSON, default={}, nullable=True)
    
    # Relationships
    document = relationship("Document", back_populates="chunks")
    
    def __repr__(self):
        return f"<DocumentChunk(id='{self.id}', document_id='{self.document_id}', index={self.chunk_index})>"


class Conversation(Base, TimestampMixin):
    """Conversation model"""
    __tablename__ = "conversations"
    
    id = Column(String(36), primary_key=True, index=True)  # UUID
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    title = Column(String(200), nullable=True)
    
    # Conversation statistics
    message_count = Column(Integer, default=0, nullable=False)
    last_message_at = Column(DateTime(timezone=True), nullable=True)
    
    # Conversation metadata
    # The attribute is "meta" because SQLAlchemy reserves "metadata". The column keeps the name "metadata".
    meta = Column("metadata", JSON, default={}, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="conversations")
    messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Conversation(id='{self.id}', user_id={self.user_id}, messages={self.message_count})>"


class ChatMessage(Base, TimestampMixin):
    """Chat message model"""
    __tablename__ = "chat_messages"
    
    id = Column(String(36), primary_key=True, index=True)  # UUID
    conversation_id = Column(String(36), ForeignKey("conversations.id"), nullable=False, index=True)
    
    # Message content
    role = Column(String(20), nullable=False)  # ChatRole enum value (user, assistant, system)
    content = Column(Text, nullable=False)
    
    # RAG information
    sources_used = Column(JSON, default=[], nullable=True)  # List of chunk IDs used
    retrieval_metadata = Column(JSON, default={}, nullable=True)
    
    # Generation metadata
    model_used = Column(String(100), nullable=True)
    provider_used = Column(String(50), nullable=True)
    tokens_used = Column(Integer, nullable=True)
    response_time = Column(Float, nullable=True)
    
    # Quality metrics
    confidence_score = Column(Float, nullable=True)
    user_feedback = Column(Integer, nullable=True)  # 1-5 rating
    
    # Message metadata
    # The attribute is "meta" because SQLAlchemy reserves "metadata". The column keeps the name "metadata".
    meta = Column("metadata", JSON, default={}, nullable=True)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    
    def __repr__(self):
        return f"<ChatMessage(id='{self.id}', role='{self.role}', conversation_id='{self.conversation_id}')>"


class UserSession(Base, TimestampMixin):
    """User session model for tracking active sessions"""
    __tablename__ = "user_sessions"
    
    id = Column(String(36), primary_key=True, index=True)  # UUID (JTI from JWT)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Session information
    token_hash = Column(String(64), nullable=False, index=True)  # Hash of JWT token
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    
    # Session metadata
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    user_agent = Column(String(500), nullable=True)
    
    # Session status
    is_active = Column(Boolean, default=True, nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    
    # Session metadata
    # The attribute is "meta" because SQLAlchemy reserves "metadata". The column keeps the name "metadata".
    meta = Column("metadata", JSON, default={}, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="user_sessions")
    
    def __repr__(self):
        return f"<UserSession(id='{self.id}', user_id={self.user_id}, active={self.is_active})>"


class SystemConfiguration(Base, TimestampMixin):
    """System configuration model for storing dynamic settings"""
    __tablename__ = "system_configurations"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Configuration key and value
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(JSON, nullable=True)
    
    # Configuration metadata
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=True, index=True)
    
    # Access control
    is_public = Column(Boolean, default=False, nullable=False)
    requires_restart = Column(Boolean, default=False, nullable=False)
    
    def __repr__(self):
        return f"<SystemConfiguration(key='{self.key}', category='{self.category}')>"


class ProcessingJob(Base, TimestampMixin):
    """Processing job model for tracking background tasks"""
    __tablename__ = "processing_jobs"
    
    id = Column(String(36), primary_key=True, index=True)  # UUID
    
    # Job information
    job_type = Column(String(50), nullable=False, index=True)  # document_processing, embedding_generation, etc.
    status = Column(String(20), nullable=False, index=True)  # pending, running, completed, failed
    
    # Associated resources
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    document_id = Column(String(36), nullable=True, index=True)
    
    # Job details
    input_data = Column(JSON, nullable=True)
    output_data = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Timing information
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    estimated_duration = Column(Float, nullable=True)  # seconds
    actual_duration = Column(Float, nullable=True)  # seconds
    
    # Progress tracking
    progress_percentage = Column(Float, default=0.0, nullable=False)
    progress_message = Column(String(200), nullable=True)
    
    # Job metadata
    # The attribute is "meta" because SQLAlchemy reserves "metadata". The column keeps the name "metadata".
    meta = Column("metadata", JSON, default={}, nullable=True)
    
    def __repr__(self):
        return f"<ProcessingJob(id='{self.id}', type='{self.job_type}', status='{self.status}')>"


class AuditLog(Base, TimestampMixin):
    """Audit log model for tracking system events"""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Event information
    event_type = Column(String(50), nullable=False, index=True)
    event_category = Column(String(30), nullable=False, index=True)  # auth, document, chat, system
    
    # Actor information
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    username = Column(String(50), nullable=True)
    ip_address = Column(String(45), nullable=True)
    
    # Resource information
    resource_type = Column(String(50), nullable=True)
    resource_id = Column(String(100), nullable=True)
    
    # Event details
    description = Column(Text, nullable=False)
    old_values = Column(JSON, nullable=True)
    new_values = Column(JSON, nullable=True)
    
    # Request context
    request_id = Column(String(36), nullable=True, index=True)
    user_agent = Column(String(500), nullable=True)
    
    # Additional metadata
    # The attribute is "meta" because SQLAlchemy reserves "metadata". The column keeps the name "metadata".
    meta = Column("metadata", JSON, default={}, nullable=True)
    
    def __repr__(self):
        return f"<AuditLog(id={self.id}, type='{self.event_type}', user_id={self.user_id})>"


class PerformanceMetric(Base, TimestampMixin):
    """Performance metrics model for system monitoring"""
    __tablename__ = "performance_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Metric information
    metric_name = Column(String(100), nullable=False, index=True)
    metric_category = Column(String(50), nullable=False, index=True)  # llm, embedding, vector_store, database
    
    # Metric values
    value = Column(Float, nullable=False)
    unit = Column(String(20), nullable=True)  # seconds, bytes, count, percentage
    
    # Context information
    provider = Column(String(50), nullable=True, index=True)
    model = Column(String(100), nullable=True)
    user_id = Column(Integer, nullable=True, index=True)
    
    # Timing information
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    # Additional context
    # The attribute is "meta" because SQLAlchemy reserves "metadata". The column keeps the name "metadata".
    meta = Column("metadata", JSON, default={}, nullable=True)
    
    def __repr__(self):
        return f"<PerformanceMetric(name='{self.metric_name}', value={self.value}, provider='{self.provider}')>"


# Database-specific optimizations and indexes

# Create indexes for better query performance
def create_additional_indexes(engine):
    """Create additional indexes for better performance"""
    from sqlalchemy import Index
    
    # User indexes
    Index('idx_users_active', User.is_active)
    Index('idx_users_role', User.role)
    
    # Document indexes
    Index('idx_documents_user_status', Document.user_id, Document.status)
    Index('idx_documents_file_type', Document.file_type)
    Index('idx_documents_created', Document.created_at)
    
    # Document chunk indexes
    Index('idx_chunks_document', DocumentChunk.document_id)
    Index('idx_chunks_hash', DocumentChunk.content_hash)
    
    # Chat message indexes
    Index('idx_messages_conversation', ChatMessage.conversation_id)
    Index('idx_messages_role', ChatMessage.role)
    Index('idx_messages_created', ChatMessage.created_at)
    
    # Conversation indexes
    Index('idx_conversations_user', Conversation.user_id)
    Index('idx_conversations_last_message', Conversation.last_message_at)
    
    # Session indexes
    Index('idx_sessions_user_active', UserSession.user_id, UserSession.is_active)
    Index('idx_sessions_expires', UserSession.expires_at)
    
    # Audit log indexes
    Index('idx_audit_user_event', AuditLog.user_id, AuditLog.event_type)
    Index('idx_audit_category_created', AuditLog.event_category, AuditLog.created_at)
    
    # Performance metrics indexes
    Index('idx_metrics_name_timestamp', PerformanceMetric.metric_name, PerformanceMetric.timestamp)
    Index('idx_metrics_provider_category', PerformanceMetric.provider, PerformanceMetric.metric_category)


# MongoDB document schemas (for when using MongoDB)
class MongoUserSchema:
    """MongoDB schema for User documents"""
    schema = {
        "_id": str,  # UUID
        "username": str,
        "email": str,
        "full_name": str,
        "hashed_password": str,
        "role": str,
        "is_active": bool,
        "last_login": datetime,
        "metadata": dict,
        "created_at": datetime,
        "updated_at": datetime
    }


class MongoDocumentSchema:
    """MongoDB schema for Document documents"""
    schema = {
        "_id": str,  # UUID
        "user_id": str,
        "title": str,
        "description": str,
        "file_type": str,
        "file_path": str,
        "file_size": int,
        "file_hash": str,
        "status": str,
        "processing_error": str,
        "content_preview": str,
        "chunk_count": int,
        "embedding_dimension": int,
        "metadata": dict,
        "chunks": list,  # Embedded chunk documents
        "created_at": datetime,
        "updated_at": datetime
    }


class MongoConversationSchema:
    """MongoDB schema for Conversation documents"""
    schema = {
        "_id": str,  # UUID
        "user_id": str,
        "title": str,
        "message_count": int,
        "last_message_at": datetime,
        "metadata": dict,
        "messages": list,  # Embedded message documents
        "created_at": datetime,
        "updated_at": datetime
    }
