"""
Enhanced Exception Classes for RAG LLM Template v2.0
Comprehensive error handling for multi-provider architecture
"""

from typing import Optional, Dict, Any


class RAGLLMTemplateError(Exception):
    """Base exception class for RAG LLM Template errors"""
    
    def __init__(self, message: str, error_code: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for API responses"""
        return {
            "error": self.__class__.__name__,
            "message": self.message,
            "error_code": self.error_code,
            "details": self.details
        }


class ConfigurationError(RAGLLMTemplateError):
    """Raised when there's a configuration error"""
    
    def __init__(self, message: str, provider: Optional[str] = None, missing_config: Optional[str] = None):
        details = {}
        if provider:
            details["provider"] = provider
        if missing_config:
            details["missing_config"] = missing_config
        
        super().__init__(message, "CONFIGURATION_ERROR", details)


class LLMServiceError(RAGLLMTemplateError):
    """Raised when there's an error with LLM services"""
    
    def __init__(self, message: str, provider: Optional[str] = None, model: Optional[str] = None, api_error: Optional[str] = None):
        details = {}
        if provider:
            details["provider"] = provider
        if model:
            details["model"] = model
        if api_error:
            details["api_error"] = api_error
        
        super().__init__(message, "LLM_SERVICE_ERROR", details)


class EmbeddingServiceError(RAGLLMTemplateError):
    """Raised when there's an error with embedding services"""
    
    def __init__(self, message: str, provider: Optional[str] = None, model: Optional[str] = None, dimension_mismatch: Optional[bool] = None):
        details = {}
        if provider:
            details["provider"] = provider
        if model:
            details["model"] = model
        if dimension_mismatch:
            details["dimension_mismatch"] = dimension_mismatch
        
        super().__init__(message, "EMBEDDING_SERVICE_ERROR", details)


class VectorStoreError(RAGLLMTemplateError):
    """Raised when there's an error with vector stores"""
    
    def __init__(self, message: str, store_type: Optional[str] = None, collection: Optional[str] = None, operation: Optional[str] = None):
        details = {}
        if store_type:
            details["store_type"] = store_type
        if collection:
            details["collection"] = collection
        if operation:
            details["operation"] = operation
        
        super().__init__(message, "VECTOR_STORE_ERROR", details)


class DatabaseError(RAGLLMTemplateError):
    """Raised when there's a database error"""
    
    def __init__(self, message: str, database_type: Optional[str] = None, operation: Optional[str] = None, table: Optional[str] = None):
        details = {}
        if database_type:
            details["database_type"] = database_type
        if operation:
            details["operation"] = operation
        if table:
            details["table"] = table
        
        super().__init__(message, "DATABASE_ERROR", details)


class DocumentProcessingError(RAGLLMTemplateError):
    """Raised when there's an error processing documents"""
    
    def __init__(self, message: str, document_id: Optional[str] = None, file_type: Optional[str] = None, stage: Optional[str] = None):
        details = {}
        if document_id:
            details["document_id"] = document_id
        if file_type:
            details["file_type"] = file_type
        if stage:
            details["processing_stage"] = stage
        
        super().__init__(message, "DOCUMENT_PROCESSING_ERROR", details)


class AuthenticationError(RAGLLMTemplateError):
    """Raised when there's an authentication error"""
    
    def __init__(self, message: str, user_id: Optional[int] = None, token_expired: Optional[bool] = None):
        details = {}
        if user_id:
            details["user_id"] = user_id
        if token_expired:
            details["token_expired"] = token_expired
        
        super().__init__(message, "AUTHENTICATION_ERROR", details)


class AuthorizationError(RAGLLMTemplateError):
    """Raised when there's an authorization error"""
    
    def __init__(self, message: str, user_id: Optional[int] = None, required_role: Optional[str] = None, resource: Optional[str] = None):
        details = {}
        if user_id:
            details["user_id"] = user_id
        if required_role:
            details["required_role"] = required_role
        if resource:
            details["resource"] = resource
        
        super().__init__(message, "AUTHORIZATION_ERROR", details)


class RetrievalError(RAGLLMTemplateError):
    """Raised when there's an error during document retrieval"""
    
    def __init__(self, message: str, query: Optional[str] = None, retrieval_mode: Optional[str] = None, chunk_count: Optional[int] = None):
        details = {}
        if query:
            details["query"] = query[:100] + "..." if len(query) > 100 else query  # Truncate long queries
        if retrieval_mode:
            details["retrieval_mode"] = retrieval_mode
        if chunk_count is not None:
            details["chunks_found"] = chunk_count
        
        super().__init__(message, "RETRIEVAL_ERROR", details)


class FileUploadError(RAGLLMTemplateError):
    """Raised when there's an error during file upload"""
    
    def __init__(self, message: str, filename: Optional[str] = None, file_size: Optional[int] = None, file_type: Optional[str] = None):
        details = {}
        if filename:
            details["filename"] = filename
        if file_size:
            details["file_size"] = file_size
        if file_type:
            details["file_type"] = file_type
        
        super().__init__(message, "FILE_UPLOAD_ERROR", details)


class RateLimitError(RAGLLMTemplateError):
    """Raised when rate limits are exceeded"""
    
    def __init__(self, message: str, provider: Optional[str] = None, retry_after: Optional[int] = None, limit_type: Optional[str] = None):
        details = {}
        if provider:
            details["provider"] = provider
        if retry_after:
            details["retry_after_seconds"] = retry_after
        if limit_type:
            details["limit_type"] = limit_type
        
        super().__init__(message, "RATE_LIMIT_ERROR", details)


class ValidationError(RAGLLMTemplateError):
    """Raised when there's a validation error"""
    
    def __init__(self, message: str, field: Optional[str] = None, value: Optional[Any] = None, constraint: Optional[str] = None):
        details = {}
        if field:
            details["field"] = field
        if value is not None:
            details["invalid_value"] = str(value)
        if constraint:
            details["constraint"] = constraint
        
        super().__init__(message, "VALIDATION_ERROR", details)


class ProviderSwitchError(RAGLLMTemplateError):
    """Raised when there's an error switching providers"""
    
    def __init__(self, message: str, from_provider: Optional[str] = None, to_provider: Optional[str] = None, component: Optional[str] = None):
        details = {}
        if from_provider:
            details["from_provider"] = from_provider
        if to_provider:
            details["to_provider"] = to_provider
        if component:
            details["component"] = component
        
        super().__init__(message, "PROVIDER_SWITCH_ERROR", details)


class TenantError(RAGLLMTemplateError):
    """Raised when there's a tenant-related error"""
    
    def __init__(self, message: str, tenant_id: Optional[str] = None, operation: Optional[str] = None, resource: Optional[str] = None):
        details = {}
        if tenant_id:
            details["tenant_id"] = tenant_id
        if operation:
            details["operation"] = operation
        if resource:
            details["resource"] = resource
        
        super().__init__(message, "TENANT_ERROR", details)


class HealthCheckError(RAGLLMTemplateError):
    """Raised when health checks fail"""
    
    def __init__(self, message: str, component: Optional[str] = None, status: Optional[Dict[str, Any]] = None):
        details = {}
        if component:
            details["component"] = component
        if status:
            details["health_status"] = status
        
        super().__init__(message, "HEALTH_CHECK_ERROR", details)


# Helper functions for common error scenarios
def provider_not_configured_error(provider_type: str, provider_name: str) -> ConfigurationError:
    """Create a standardized error for unconfigured providers"""
    return ConfigurationError(
        f"{provider_type} provider '{provider_name}' is not properly configured",
        provider=provider_name,
        missing_config=f"{provider_name.upper()}_API_KEY or related settings"
    )


def api_key_missing_error(provider: str, key_name: str) -> ConfigurationError:
    """Create a standardized error for missing API keys"""
    return ConfigurationError(
        f"API key for {provider} is missing or invalid",
        provider=provider,
        missing_config=key_name
    )


def model_not_found_error(provider: str, model: str) -> LLMServiceError:
    """Create a standardized error for model not found"""
    return LLMServiceError(
        f"Model '{model}' not found or not accessible",
        provider=provider,
        model=model
    )


def dimension_mismatch_error(expected: int, actual: int, provider: str) -> EmbeddingServiceError:
    """Create a standardized error for embedding dimension mismatch"""
    return EmbeddingServiceError(
        f"Embedding dimension mismatch: expected {expected}, got {actual}",
        provider=provider,
        dimension_mismatch=True
    )


def vector_store_connection_error(store_type: str, connection_url: str = None) -> VectorStoreError:
    """Create a standardized error for vector store connection issues"""
    message = f"Failed to connect to {store_type} vector store"
    if connection_url:
        message += f" at {connection_url}"
    
    return VectorStoreError(
        message,
        store_type=store_type,
        operation="connection"
    )


def document_format_not_supported_error(file_type: str, supported_types: list) -> DocumentProcessingError:
    """Create a standardized error for unsupported document formats"""
    return DocumentProcessingError(
        f"Document format '{file_type}' is not supported. Supported formats: {', '.join(supported_types)}",
        file_type=file_type,
        stage="format_validation"
    )


def insufficient_permissions_error(user_id: int, required_role: str, resource: str) -> AuthorizationError:
    """Create a standardized error for insufficient permissions"""
    return AuthorizationError(
        f"Insufficient permissions to access {resource}",
        user_id=user_id,
        required_role=required_role,
        resource=resource
    )


def rate_limit_exceeded_error(provider: str, retry_after: int = None) -> RateLimitError:
    """Create a standardized error for rate limit exceeded"""
    return RateLimitError(
        f"Rate limit exceeded for {provider}",
        provider=provider,
        retry_after=retry_after,
        limit_type="requests_per_minute"
    )
