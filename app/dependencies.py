from typing import Dict, Any, Optional
from dependency_injector import containers, providers
from dependency_injector.wiring import Provide, inject

from app.db.database_factory import DatabaseFactory
from app.generation.llm_factory import LangChainLLMFactory
from app.embeddings.embedding_factory import EmbeddingFactory
from app.retrieval.vector_store_factory import VectorStoreFactory
from app.ingestion.document_processor import DocumentProcessor
from app.generation.chat_service import ChatService
from app.auth.auth_service import AuthService
from app.exceptions import ConfigurationError, LLMServiceError, EmbeddingServiceError, VectorStoreError
from app.logger import logger
from config import settings


class Container(containers.DeclarativeContainer):
    """Enhanced dependency injection container with pluggable components"""
    
    # Configuration
    config = providers.Object(settings)
    
    # Database Adapter - Pluggable based on configuration
    database_adapter = providers.Singleton(
        DatabaseFactory.create_adapter,
        settings=config
    )
    
    # Database Session Factory
    database_session = providers.Resource(
        lambda adapter: adapter.get_session(),
        adapter=database_adapter
    )
    
    # LLM Factory and Service - Now using LangChain
    llm_factory = providers.Singleton(LangChainLLMFactory, config=config)
    llm_service = providers.Factory(
        llm_factory.provided.create_llm,
        provider=config.llm_provider
    )
    
    # Embedding Factory and Service - Enhanced with multiple providers
    embedding_factory = providers.Singleton(EmbeddingFactory, config=config)
    embedding_service = providers.Factory(
        embedding_factory.provided.create_embedding_service,
        provider=config.embedding_provider
    )
    
    # Vector Store - Pluggable based on configuration
    vector_store = providers.Singleton(
        VectorStoreFactory.create_vector_store,
        store_type=config.vector_store_type,
        settings=config,
        embedding_service=embedding_service
    )
    
    # Document Processing
    document_processor = providers.Singleton(
        DocumentProcessor,
        chunk_size=config.chunk_size,
        chunk_overlap=config.chunk_overlap,
        embedding_service=embedding_service
    )
    
    # Document Retriever - Create a simple retriever for now
    from app.retrieval.retriever import DocumentRetriever
    
    document_retriever = providers.Singleton(
        DocumentRetriever,
        vector_store=vector_store,
        max_chunks=config.max_chunks_returned,
        similarity_threshold=config.similarity_threshold
    )
    
    # Chat Service - Enhanced with LangChain integration
    chat_service = providers.Singleton(
        ChatService,
        llm_service=llm_service,
        document_retriever=document_retriever,
        use_vector_search=config.use_vector_search,
        database_session=database_session,
        settings=config
    )
    
    # Authentication Service
    auth_service = providers.Singleton(
        AuthService,
        secret_key=config.secret_key,
        algorithm=config.algorithm,
        access_token_expire_minutes=config.access_token_expire_minutes,
        database_session=database_session
    )

    async def init_resources(self):
        """Initialize async resources"""
        try:
            logger.info("🔧 Initializing dependency container resources...")
            
            # Initialize database
            logger.info("📊 Initializing database adapter...")
            db_adapter = self.database_adapter()
            await db_adapter.initialize()
            await db_adapter.create_tables()
            logger.info("✅ Database adapter initialized successfully")
            
            # Initialize vector store
            logger.info("🗄️ Initializing vector store...")
            vector_store = self.vector_store()
            if hasattr(vector_store, 'initialize'):
                await vector_store.initialize()
            logger.info("✅ Vector store initialized successfully")
            
            # Initialize embedding service if needed
            logger.info("🧠 Initializing embedding service...")
            embedding_service = self.embedding_service()
            if hasattr(embedding_service, 'initialize'):
                await embedding_service.initialize()
            logger.info("✅ Embedding service initialized successfully")
            
            # Initialize LLM service
            logger.info("🤖 Initializing LLM service...")
            llm_service = self.llm_service()
            logger.info("✅ LLM service initialized successfully")
            
            logger.info("🎉 All dependency container resources initialized successfully")
                
        except Exception as e:
            logger.error(f"❌ Error initializing resources: {e}")
            raise ConfigurationError(f"Failed to initialize system resources: {str(e)}")
        
    async def shutdown_resources(self):
        """Cleanup resources on shutdown"""
        try:
            logger.info("🔄 Shutting down dependency container resources...")
            
            # Cleanup vector store connections
            vector_store = self.vector_store()
            if hasattr(vector_store, 'close'):
                await vector_store.close()
            logger.info("✅ Vector store connections closed")
            
            # Cleanup database connections
            db_adapter = self.database_adapter()
            if hasattr(db_adapter, 'close'):
                await db_adapter.close()
            logger.info("✅ Database connections closed")
            
            logger.info("✅ All resources shut down successfully")
            
        except Exception as e:
            logger.error(f"❌ Error shutting down resources: {e}")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health of all components"""
        health_status = {}
        
        try:
            # Check database health
            db_adapter = self.database_adapter()
            health_status["database"] = await db_adapter.health_check()
        except Exception as e:
            health_status["database"] = False
            health_status["database_error"] = str(e)
            logger.warning(f"Database health check failed: {e}")
        
        try:
            # Check vector store health
            vector_store = self.vector_store()
            if hasattr(vector_store, 'get_collection_stats'):
                stats = await vector_store.get_collection_stats()
                health_status["vector_store"] = True
                health_status["vector_store_stats"] = stats
            else:
                # Basic health check
                health_status["vector_store"] = True
        except Exception as e:
            health_status["vector_store"] = False
            health_status["vector_store_error"] = str(e)
            logger.warning(f"Vector store health check failed: {e}")
        
        try:
            # Check embedding service
            embedding_service = self.embedding_service()
            if hasattr(embedding_service, 'embed_text'):
                test_embedding = await embedding_service.embed_text("test")
                health_status["embedding_service"] = len(test_embedding) > 0
                health_status["embedding_dimension"] = len(test_embedding)
            else:
                # Basic health check
                health_status["embedding_service"] = True
        except Exception as e:
            health_status["embedding_service"] = False
            health_status["embedding_error"] = str(e)
            logger.warning(f"Embedding service health check failed: {e}")
        
        try:
            # Check LLM service
            llm_service = self.llm_service()
            health_status["llm_service"] = True
        except Exception as e:
            health_status["llm_service"] = False
            health_status["llm_error"] = str(e)
            logger.warning(f"LLM service health check failed: {e}")
        
        # Overall health - at least database should be healthy
        critical_services = ["database"]
        health_status["overall"] = all([
            health_status.get(service, False) for service in critical_services
        ])
        
        return health_status


# Global container instance
container = Container()


def get_container() -> Container:
    """Get the dependency injection container"""
    return container


# Enhanced dependency injection functions for FastAPI
def get_database_adapter():
    return Provide[Container.database_adapter]


def get_database_session():
    return Provide[Container.database_session]


def get_llm_factory():
    return Provide[Container.llm_factory]


def get_llm_service():
    return Provide[Container.llm_service]


def get_embedding_factory():
    return Provide[Container.embedding_factory]


def get_embedding_service():
    return Provide[Container.embedding_service]


def get_vector_store():
    return Provide[Container.vector_store]


def get_document_processor():
    return Provide[Container.document_processor]


def get_document_retriever():
    return Provide[Container.document_retriever]


def get_chat_service():
    return Provide[Container.chat_service]


def get_auth_service():
    return Provide[Container.auth_service]


# Factory access functions
def get_available_llm_providers() -> list:
    """Get list of available LLM providers"""
    factory = container.llm_factory()
    return factory.list_providers()


def get_available_embedding_providers() -> list:
    """Get list of available embedding providers"""
    factory = container.embedding_factory()
    return factory.list_providers()


def get_available_vector_stores() -> list:
    """Get list of available vector stores"""
    return VectorStoreFactory.list_stores()


def get_available_databases() -> list:
    """Get list of available databases"""
    return ["postgresql", "mysql", "sqlite", "mongodb"]


# Dynamic provider switching (for advanced use cases)
async def switch_llm_provider(provider: str):
    """Switch LLM provider at runtime"""
    try:
        factory = container.llm_factory()
        new_service = factory.create_llm(provider)
        # Note: This would require more complex state management in production
        return new_service
    except Exception as e:
        raise ValueError(f"Failed to switch LLM provider to {provider}: {str(e)}")


async def switch_embedding_provider(provider: str):
    """Switch embedding provider at runtime"""
    try:
        factory = container.embedding_factory()
        new_service = factory.create_embedding_service(provider)
        return new_service
    except Exception as e:
        raise ValueError(f"Failed to switch embedding provider to {provider}: {str(e)}")


# Configuration validation
def validate_configuration():
    """Validate the current configuration"""
    errors = []
    
    try:
        # Validate database configuration
        if settings.database_type not in get_available_databases():
            errors.append(f"Invalid database type: {settings.database_type}")
        
        # Validate LLM provider configuration
        try:
            available_llm = get_available_llm_providers()
            if settings.llm_provider not in available_llm:
                errors.append(f"Invalid LLM provider: {settings.llm_provider}")
        except Exception as e:
            logger.warning(f"Could not validate LLM providers: {e}")
        
        # Validate embedding provider configuration
        try:
            available_embedding = get_available_embedding_providers()
            if settings.embedding_provider not in available_embedding:
                errors.append(f"Invalid embedding provider: {settings.embedding_provider}")
        except Exception as e:
            logger.warning(f"Could not validate embedding providers: {e}")
        
        # Validate vector store configuration
        try:
            available_vector = get_available_vector_stores()
            if settings.vector_store_type not in available_vector:
                errors.append(f"Invalid vector store type: {settings.vector_store_type}")
        except Exception as e:
            logger.warning(f"Could not validate vector stores: {e}")
        
        # Provider-specific validations
        if settings.llm_provider == "azure_openai":
            if not settings.azure_openai_api_key:
                errors.append("Azure OpenAI API key is required")
            if not settings.azure_openai_endpoint:
                errors.append("Azure OpenAI endpoint is required")
        
        if settings.llm_provider == "openai":
            if not settings.openai_api_key:
                errors.append("OpenAI API key is required")
        
        if settings.llm_provider == "anthropic":
            if not settings.anthropic_api_key:
                errors.append("Anthropic API key is required")
        
        if settings.llm_provider == "google":
            if not settings.google_api_key:
                errors.append("Google API key is required")
        
        if settings.vector_store_type == "pinecone":
            if not settings.pinecone_api_key:
                errors.append("Pinecone API key is required")
            if not settings.pinecone_environment:
                errors.append("Pinecone environment is required")
        
        if settings.vector_store_type == "weaviate":
            if not settings.weaviate_url:
                errors.append("Weaviate URL is required")
        
        if settings.vector_store_type == "qdrant":
            if not settings.qdrant_url:
                errors.append("Qdrant URL is required")
        
        # Database URL validation
        if settings.database_type in ["postgresql", "mysql"] and not settings.get_database_url():
            errors.append(f"Database URL is required for {settings.database_type}")
        
        # Secret key validation
        if not settings.secret_key:
            errors.append("SECRET_KEY is required for authentication")
        
    except Exception as e:
        logger.error(f"Error during configuration validation: {e}")
        errors.append(f"Configuration validation failed: {str(e)}")
    
    return errors


# Helper function to get system info
async def get_system_info() -> Dict[str, Any]:
    """Get comprehensive system information"""
    return {
        "configuration": {
            "database_type": settings.database_type,
            "vector_store_type": settings.vector_store_type,
            "llm_provider": settings.llm_provider,
            "embedding_provider": settings.embedding_provider,
        },
        "available_providers": {
            "llm": get_available_llm_providers(),
            "embedding": get_available_embedding_providers(),
            "vector_store": get_available_vector_stores(),
            "database": get_available_databases(),
        },
        "health": await container.health_check(),
        "configuration_errors": validate_configuration()
    }
