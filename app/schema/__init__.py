"""
Enhanced Schema Definitions for RAG LLM Template v2.0
Comprehensive Pydantic models for multi-provider architecture
"""

from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from pydantic import BaseModel, Field, validator, EmailStr
from enum import Enum
import uuid

from app.enums import (
    LLMProvider, 
    EmbeddingProvider, 
    VectorStoreType, 
    DatabaseType,
    DocumentStatus, 
    ChatRole, 
    FileType, 
    UserRole,
    RetrievalMode,
    ChunkingStrategy
)


# ============================================================================
# Base Models
# ============================================================================

class TimestampMixin(BaseModel):
    """Mixin for models with timestamps"""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class UUIDMixin(BaseModel):
    """Mixin for models with UUID"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))


# ============================================================================
# Configuration Models
# ============================================================================

class SystemConfiguration(BaseModel):
    """System configuration model"""
    llm_provider: LLMProvider
    embedding_provider: EmbeddingProvider
    vector_store_type: VectorStoreType
    database_type: DatabaseType
    retrieval_mode: RetrievalMode = RetrievalMode.SIMILARITY
    chunking_strategy: ChunkingStrategy = ChunkingStrategy.FIXED_SIZE
    
    # Advanced settings
    chunk_size: int = Field(default=1000, ge=100, le=8000)
    chunk_overlap: int = Field(default=200, ge=0, le=1000)
    max_chunks_returned: int = Field(default=5, ge=1, le=20)
    similarity_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    
    @validator('chunk_overlap')
    def validate_chunk_overlap(cls, v, values):
        if 'chunk_size' in values and v >= values['chunk_size']:
            raise ValueError('chunk_overlap must be less than chunk_size')
        return v


class ProviderConfiguration(BaseModel):
    """Provider-specific configuration"""
    provider: Union[LLMProvider, EmbeddingProvider, VectorStoreType]
    configuration: Dict[str, Any]
    enabled: bool = True
    priority: int = Field(default=1, ge=1, le=10)


class TenantConfiguration(BaseModel):
    """Tenant-specific configuration for multi-tenant setups"""
    tenant_id: str
    name: str
    llm_provider: LLMProvider
    embedding_provider: EmbeddingProvider
    vector_store_type: VectorStoreType
    custom_settings: Dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# User Management Models
# ============================================================================

class UserBase(BaseModel):
    """Base user model"""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = Field(None, max_length=100)
    role: UserRole = UserRole.USER
    is_active: bool = True


class UserCreate(UserBase):
    """User creation model"""
    password: str = Field(..., min_length=8, max_length=100)
    
    @validator('password')
    def validate_password(cls, v):
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        return v


class UserUpdate(BaseModel):
    """User update model"""
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, max_length=100)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase, TimestampMixin):
    """User response model"""
    id: int
    last_login: Optional[datetime] = None


class UserLogin(BaseModel):
    """User login model"""
    username_or_email: str
    password: str


class Token(BaseModel):
    """Token response model"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


# ============================================================================
# Document Management Models
# ============================================================================

class DocumentBase(BaseModel):
    """Base document model"""
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    file_type: FileType
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DocumentCreate(DocumentBase):
    """Document creation model"""
    content: Optional[str] = None  # For text-based documents
    
    @validator('metadata')
    def validate_metadata(cls, v):
        # Ensure metadata doesn't contain sensitive information
        forbidden_keys = ['password', 'secret', 'key', 'token']
        for key in v.keys():
            if any(forbidden in key.lower() for forbidden in forbidden_keys):
                raise ValueError(f'Metadata key "{key}" not allowed')
        return v


class DocumentUpdate(BaseModel):
    """Document update model"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    metadata: Optional[Dict[str, Any]] = None


class DocumentResponse(DocumentBase, TimestampMixin):
    """Document response model"""
    id: str
    user_id: int
    status: DocumentStatus
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    chunk_count: Optional[int] = 0
    processing_error: Optional[str] = None
    embedding_dimension: Optional[int] = None


class DocumentChunk(BaseModel):
    """Document chunk model"""
    id: str
    document_id: str = Field(default="unknown")
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    chunk_index: int = Field(default=0, ge=0)
    start_position: Optional[int] = None
    end_position: Optional[int] = None
    score: Optional[float] = Field(None, ge=0.0, le=1.0)


class DocumentUploadResponse(BaseModel):
    """Document upload response"""
    document_id: str
    message: str
    status: DocumentStatus
    processing_started: bool = False


class DocumentStats(BaseModel):
    """Document statistics"""
    total_documents: int
    documents_by_status: Dict[DocumentStatus, int]
    documents_by_type: Dict[FileType, int]
    total_chunks: int
    avg_chunks_per_document: float
    total_size_bytes: int


# ============================================================================
# Chat and RAG Models
# ============================================================================

class ChatMessage(BaseModel):
    """Chat message model"""
    role: ChatRole
    content: str = Field(..., min_length=1, max_length=10000)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ChatRequest(BaseModel):
    """Chat request model"""
    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[str] = None
    document_ids: Optional[List[str]] = None
    use_rag: bool = True
    retrieval_mode: Optional[RetrievalMode] = None
    max_chunks: Optional[int] = Field(None, ge=1, le=20)
    similarity_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(None, ge=1, le=4000)
    
    # Advanced RAG options
    context_window: Optional[int] = Field(None, ge=1000, le=32000)
    enable_compression: bool = False
    enable_multi_query: bool = False
    
    @validator('document_ids')
    def validate_document_ids(cls, v):
        if v and len(v) > 50:
            raise ValueError('Maximum 50 document IDs allowed')
        return v


class ChatResponse(BaseModel):
    """Chat response model"""
    message: str
    conversation_id: str
    message_id: str
    sources: List[DocumentChunk] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    # Provider information
    llm_provider: Optional[str] = None
    embedding_provider: Optional[str] = None
    model_used: Optional[str] = None
    
    # Performance metrics
    response_time: Optional[float] = None
    tokens_used: Optional[int] = None
    chunks_retrieved: Optional[int] = None
    
    # Confidence and quality metrics
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    source_relevance: Optional[float] = Field(None, ge=0.0, le=1.0)


class ConversationBase(BaseModel):
    """Base conversation model"""
    title: Optional[str] = Field(None, max_length=200)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ConversationCreate(ConversationBase):
    """Conversation creation model"""
    pass


class ConversationResponse(ConversationBase, TimestampMixin):
    """Conversation response model"""
    id: str
    user_id: int
    message_count: int = 0
    last_message_at: Optional[datetime] = None


class ConversationHistory(BaseModel):
    """Conversation history model"""
    conversation: ConversationResponse
    messages: List[ChatMessage]
    total_messages: int
    page: int
    page_size: int


# ============================================================================
# Advanced RAG Models
# ============================================================================

class RAGConfiguration(BaseModel):
    """RAG system configuration"""
    retrieval_mode: RetrievalMode = RetrievalMode.SIMILARITY
    chunking_strategy: ChunkingStrategy = ChunkingStrategy.FIXED_SIZE
    chunk_size: int = Field(default=1000, ge=100, le=8000)
    chunk_overlap: int = Field(default=200, ge=0, le=1000)
    max_chunks_returned: int = Field(default=5, ge=1, le=20)
    similarity_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    
    # Advanced settings
    enable_mmr: bool = False
    mmr_diversity_bias: float = Field(default=0.5, ge=0.0, le=1.0)
    enable_contextual_compression: bool = False
    enable_multi_query_retrieval: bool = False
    rerank_results: bool = False


class RetrievalResult(BaseModel):
    """Retrieval result model"""
    chunks: List[DocumentChunk]
    query: str
    retrieval_mode: RetrievalMode
    total_chunks_found: int
    retrieval_time: float
    metadata: Dict[str, Any] = Field(default_factory=dict)


class EmbeddingRequest(BaseModel):
    """Embedding generation request"""
    texts: List[str] = Field(..., min_items=1, max_items=100)
    model: Optional[str] = None
    
    @validator('texts')
    def validate_texts(cls, v):
        for text in v:
            if len(text) > 8000:
                raise ValueError('Text length cannot exceed 8000 characters')
        return v


class EmbeddingResponse(BaseModel):
    """Embedding generation response"""
    embeddings: List[List[float]]
    model: str
    provider: str
    dimension: int
    processing_time: float


# ============================================================================
# Health and Monitoring Models
# ============================================================================

class ComponentHealth(BaseModel):
    """Component health status"""
    component: str
    status: bool
    response_time: Optional[float] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SystemHealth(BaseModel):
    """System health status"""
    overall_status: bool
    components: List[ComponentHealth]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str = "2.0.0"


class SystemInfo(BaseModel):
    """System information"""
    version: str = "2.0.0"
    configuration: SystemConfiguration
    available_providers: Dict[str, List[str]]
    health: SystemHealth
    uptime: Optional[str] = None
    performance_metrics: Dict[str, Any] = Field(default_factory=dict)


class PerformanceMetrics(BaseModel):
    """Performance metrics"""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    avg_response_time: float = 0.0
    avg_tokens_per_request: float = 0.0
    provider_usage: Dict[str, int] = Field(default_factory=dict)
    error_rates: Dict[str, float] = Field(default_factory=dict)


# ============================================================================
# File Upload Models
# ============================================================================

class FileUploadMetadata(BaseModel):
    """File upload metadata"""
    filename: str
    content_type: str
    size: int
    checksum: Optional[str] = None


class BatchUploadRequest(BaseModel):
    """Batch file upload request"""
    files: List[FileUploadMetadata]
    processing_options: Dict[str, Any] = Field(default_factory=dict)
    
    @validator('files')
    def validate_files(cls, v):
        if len(v) > 20:
            raise ValueError('Maximum 20 files per batch')
        return v


class BatchUploadResponse(BaseModel):
    """Batch file upload response"""
    batch_id: str
    total_files: int
    successful_uploads: List[str]
    failed_uploads: List[Dict[str, str]]
    processing_status: str


# ============================================================================
# Error Models
# ============================================================================

class ErrorDetail(BaseModel):
    """Error detail model"""
    field: Optional[str] = None
    message: str
    code: Optional[str] = None


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: str
    errors: Optional[List[ErrorDetail]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: Optional[str] = None


# ============================================================================
# Provider-Specific Models
# ============================================================================

class ProviderStatus(BaseModel):
    """Provider status model"""
    provider: str
    type: str  # llm, embedding, vector_store, database
    available: bool
    configuration_valid: bool
    last_check: datetime = Field(default_factory=datetime.utcnow)
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ProviderSwitchRequest(BaseModel):
    """Provider switch request"""
    component: str  # llm, embedding, vector_store
    from_provider: str
    to_provider: str
    validate_only: bool = False


class ProviderSwitchResponse(BaseModel):
    """Provider switch response"""
    success: bool
    message: str
    component: str
    old_provider: str
    new_provider: str
    validation_errors: Optional[List[str]] = None
    switch_time: Optional[float] = None


# ============================================================================
# Multi-Tenant Models
# ============================================================================

class TenantCreate(BaseModel):
    """Tenant creation model"""
    name: str = Field(..., min_length=1, max_length=100)
    llm_provider: LLMProvider
    embedding_provider: EmbeddingProvider
    vector_store_type: VectorStoreType
    custom_settings: Dict[str, Any] = Field(default_factory=dict)


class TenantResponse(TenantConfiguration, TimestampMixin):
    """Tenant response model"""
    id: str
    users_count: int = 0
    documents_count: int = 0
    conversations_count: int = 0


class TenantUsage(BaseModel):
    """Tenant usage statistics"""
    tenant_id: str
    period_start: datetime
    period_end: datetime
    api_calls: int
    tokens_used: int
    documents_processed: int
    storage_used_bytes: int
    costs: Dict[str, float] = Field(default_factory=dict)


# ============================================================================
# Streaming Models
# ============================================================================

class StreamingChatRequest(ChatRequest):
    """Streaming chat request"""
    stream: bool = True


class StreamingChatChunk(BaseModel):
    """Streaming chat response chunk"""
    chunk_id: str
    conversation_id: str
    content: str
    is_final: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Validation Helpers
# ============================================================================

def validate_provider_configuration(provider: str, config: Dict[str, Any]) -> List[str]:
    """Validate provider configuration"""
    errors = []
    
    if provider == "openai":
        if not config.get("api_key"):
            errors.append("OpenAI API key is required")
    elif provider == "azure_openai":
        required_fields = ["api_key", "endpoint", "deployment_name"]
        for field in required_fields:
            if not config.get(field):
                errors.append(f"Azure OpenAI {field} is required")
    elif provider == "pinecone":
        required_fields = ["api_key", "environment"]
        for field in required_fields:
            if not config.get(field):
                errors.append(f"Pinecone {field} is required")
    
    return errors


# ============================================================================
# Classes kept from the earlier version of this package
# ============================================================================
#
# BaseSchema sets use_enum_values, so an enum field given as input holds its
# plain value. Every class above extends BaseModel and keeps the enum member,
# which code such as chat_service.py needs when it reads
# request.retrieval_mode.value. Extend BaseModel for a new schema, not
# BaseSchema.

class BaseSchema(BaseModel):
    """Base schema with common fields"""

    class Config:
        from_attributes = True
        use_enum_values = True


class TokenData(BaseSchema):
    """Token data schema"""
    user_id: Optional[int] = None
    username: Optional[str] = None


class HealthResponse(BaseSchema):
    """Health check response schema"""
    status: str = Field(..., description="Service status")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Check timestamp")
    version: str = Field(..., description="Application version")
    dependencies: Dict[str, str] = Field(default_factory=dict, description="Dependency status")


class FileUploadResponse(BaseSchema):
    """File upload response schema"""
    filename: str = Field(..., description="Uploaded filename")
    file_size: int = Field(..., description="File size in bytes")
    file_type: str = Field(..., description="File type")
    document_id: int = Field(..., description="Created document ID")
