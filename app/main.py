"""
Enhanced RAG LLM Template Main Application
Version 2.0 - Multi-Provider Architecture with LangChain Integration
"""

from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn
from typing import Dict, Any

from app.dependencies import container, get_system_info, validate_configuration
from app.views import chat, documents, auth, health
from app.exceptions import (
    LLMServiceError, 
    EmbeddingServiceError, 
    VectorStoreError, 
    ConfigurationError,
    DocumentProcessingError
)
from app.logger import logger
from config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Enhanced application lifespan with multi-provider initialization"""
    
    logger.info("🚀 Starting RAG LLM Template v2.0")
    logger.info(f"📊 Configuration: LLM={settings.llm_provider}, Embeddings={settings.embedding_provider}")
    logger.info(f"🗄️ Database: {settings.database_type}, Vector Store: {settings.vector_store_type}")
    
    try:
        # Validate configuration before starting
        config_errors = validate_configuration()
        if config_errors:
            logger.error("❌ Configuration errors found:")
            for error in config_errors:
                logger.error(f"  - {error}")
            raise ConfigurationError(f"Configuration validation failed: {config_errors}")
        
        # Initialize all resources
        logger.info("🔧 Initializing system components...")
        await container.init_resources()
        
        # Wire dependencies
        container.wire(modules=["app.views.chat", "app.views.documents", "app.views.auth", "app.views.health"])
        
        # Perform health check
        health_status = await container.health_check()
        if not health_status.get("overall", False):
            logger.warning("⚠️ Some components failed health check")
            for component, status in health_status.items():
                if component != "overall" and not status:
                    logger.warning(f"  - {component}: Failed")
        else:
            logger.info("✅ All components healthy")
        
        # Log system information
        system_info = await get_system_info()
        logger.info(f"🤖 Available LLM providers: {system_info['available_providers']['llm']}")
        logger.info(f"🧠 Available embedding providers: {system_info['available_providers']['embedding']}")
        logger.info(f"📊 Available vector stores: {system_info['available_providers']['vector_store']}")
        
        logger.info("🎉 RAG LLM Template v2.0 started successfully!")
        
        yield
        
    except Exception as e:
        logger.error(f"❌ Failed to start application: {str(e)}")
        raise
    finally:
        # Cleanup resources
        logger.info("🔄 Shutting down RAG LLM Template...")
        try:
            await container.shutdown_resources()
            logger.info("✅ Shutdown completed successfully")
        except Exception as e:
            logger.error(f"❌ Error during shutdown: {str(e)}")


# Create FastAPI application with enhanced configuration
app = FastAPI(
    title="RAG LLM Template v2.0",
    description="""
    ## Enhanced Multi-Provider RAG Application
    
    A production-ready template for building Retrieval-Augmented Generation applications with:
    
    ### 🤖 **Multi-LLM Support**
    - Azure OpenAI, OpenAI, Anthropic Claude, Google Gemini, Ollama (local models)
    
    ### 🧠 **Multiple Embedding Providers** 
    - Local models, OpenAI, Azure OpenAI, Google, Ollama, Cohere, Anthropic (fallback)
    
    ### 📊 **Pluggable Vector Stores**
    - ChromaDB, Pinecone, Weaviate, Qdrant
    
    ### 🗄️ **Multiple Database Options**
    - PostgreSQL, MySQL, SQLite, MongoDB
    
    ### 🔗 **LangChain Integration**
    - Advanced retrieval strategies (MMR, contextual compression, multi-query)
    - Composable pipelines and enhanced document processing
    
    ### 🔧 **Plug-and-Play Architecture**
    - Switch entire AI stack via environment variables
    - Runtime provider switching capabilities
    - Multi-tenant support with per-tenant configurations
    
    **Configuration:** 
    - LLM Provider: `{llm_provider}`
    - Embedding Provider: `{embedding_provider}`  
    - Vector Store: `{vector_store_type}`
    - Database: `{database_type}`
    """.format(
        llm_provider=settings.llm_provider,
        embedding_provider=settings.embedding_provider,
        vector_store_type=settings.vector_store_type,
        database_type=settings.database_type
    ),
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
    contact={
        "name": "RAG LLM Template Support",
        "url": "https://github.com/your-org/rag-llm-template",
        "email": "support@yourorg.com",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    },
)

# Enhanced CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug else ["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Enhanced global exception handlers
@app.exception_handler(ConfigurationError)
async def configuration_error_handler(request, exc: ConfigurationError):
    logger.error(f"Configuration error: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Configuration Error",
            "detail": str(exc),
            "type": "configuration_error",
            "suggestions": [
                "Check your environment variables",
                "Verify API keys are set correctly",
                "Ensure selected providers are properly configured"
            ]
        }
    )


@app.exception_handler(LLMServiceError)
async def llm_service_error_handler(request, exc: LLMServiceError):
    logger.error(f"LLM service error: {str(exc)}")
    return JSONResponse(
        status_code=503,
        content={
            "error": "LLM Service Error",
            "detail": str(exc),
            "type": "llm_service_error",
            "current_provider": settings.llm_provider
        }
    )


@app.exception_handler(EmbeddingServiceError)
async def embedding_service_error_handler(request, exc: EmbeddingServiceError):
    logger.error(f"Embedding service error: {str(exc)}")
    return JSONResponse(
        status_code=503,
        content={
            "error": "Embedding Service Error", 
            "detail": str(exc),
            "type": "embedding_service_error",
            "current_provider": settings.embedding_provider
        }
    )


@app.exception_handler(VectorStoreError)
async def vector_store_error_handler(request, exc: VectorStoreError):
    logger.error(f"Vector store error: {str(exc)}")
    return JSONResponse(
        status_code=503,
        content={
            "error": "Vector Store Error",
            "detail": str(exc), 
            "type": "vector_store_error",
            "current_store": settings.vector_store_type
        }
    )


@app.exception_handler(DocumentProcessingError)
async def document_processing_error_handler(request, exc: DocumentProcessingError):
    logger.error(f"Document processing error: {str(exc)}")
    return JSONResponse(
        status_code=422,
        content={
            "error": "Document Processing Error",
            "detail": str(exc),
            "type": "document_processing_error"
        }
    )


# Include enhanced API routers
app.include_router(
    health.router,
    prefix="/health",
    tags=["Health & System Info"]
)

app.include_router(
    auth.router,
    prefix="/auth",
    tags=["Authentication"]
)

app.include_router(
    chat.router,
    prefix="/chat",
    tags=["Chat & RAG"]
)

app.include_router(
    documents.router,
    prefix="/documents", 
    tags=["Document Management"]
)


# Enhanced root endpoint with system information
@app.get("/")
async def root():
    """Enhanced root endpoint with system information"""
    try:
        system_info = await get_system_info()
        return {
            "message": "🚀 RAG LLM Template v2.0 - Multi-Provider Architecture",
            "version": "2.0.0",
            "status": "operational",
            "configuration": {
                "llm_provider": settings.llm_provider,
                "embedding_provider": settings.embedding_provider,
                "vector_store_type": settings.vector_store_type,
                "database_type": settings.database_type,
            },
            "features": [
                "Multi-LLM Support (Azure OpenAI, OpenAI, Anthropic, Google, Ollama)",
                "Multiple Embedding Providers (Local, OpenAI, Google, Cohere, etc.)",
                "Pluggable Vector Stores (ChromaDB, Pinecone, Weaviate, Qdrant)",
                "Multiple Database Options (PostgreSQL, MySQL, SQLite, MongoDB)",
                "LangChain Integration with Advanced Retrieval",
                "Plug-and-Play Configuration",
                "Multi-Tenant Support"
            ],
            "endpoints": {
                "docs": "/docs",
                "health": "/health",
                "system_info": "/health/detailed",
                "chat": "/chat",
                "documents": "/documents"
            },
            "system_health": system_info.get("health", {}).get("overall", False)
        }
    except Exception as e:
        logger.error(f"Error in root endpoint: {str(e)}")
        return {
            "message": "🚀 RAG LLM Template v2.0",
            "version": "2.0.0", 
            "status": "degraded",
            "error": str(e)
        }


# Enhanced metrics endpoint
@app.get("/metrics")
async def get_metrics():
    """Get basic application metrics"""
    try:
        health_status = await container.health_check()
        
        return {
            "timestamp": "2024-01-01T00:00:00Z",  # Would use actual timestamp
            "uptime": "0h 0m 0s",  # Would calculate actual uptime
            "configuration": {
                "llm_provider": settings.llm_provider,
                "embedding_provider": settings.embedding_provider,
                "vector_store": settings.vector_store_type,
                "database": settings.database_type
            },
            "health": health_status,
            "requests": {
                "total": 0,  # Would track actual metrics
                "successful": 0,
                "failed": 0
            }
        }
    except Exception as e:
        logger.error(f"Error getting metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    # Enhanced development server
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        workers=1 if settings.debug else 4,
        server_header=False,
        date_header=False,
        access_log=settings.debug
    )
