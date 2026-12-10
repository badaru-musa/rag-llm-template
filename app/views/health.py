"""
Enhanced Health and System Information Endpoints
Comprehensive health monitoring for multi-provider architecture
"""

from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
import time
from datetime import datetime, timedelta

from app.dependencies import (
    get_container,
    get_system_info,
    validate_configuration,
    get_available_llm_providers,
    get_available_embedding_providers,
    get_available_vector_stores,
    get_available_databases
)
from app.schema import (
    SystemHealth,
    ComponentHealth,
    SystemInfo,
    PerformanceMetrics,
    ProviderStatus,
    SystemConfiguration
)
from app.logger import logger
from config import settings

router = APIRouter()


@router.get("/", response_model=SystemHealth)
async def health_check():
    """Basic health check endpoint"""
    try:
        container = get_container()
        health_status = await container.health_check()
        
        components = []
        for component, status in health_status.items():
            if component == "overall":
                continue
            
            component_health = ComponentHealth(
                component=component,
                status=isinstance(status, bool) and status,
                error=health_status.get(f"{component}_error") if not status else None,
                metadata={}
            )
            components.append(component_health)
        
        return SystemHealth(
            overall_status=health_status.get("overall", False),
            components=components
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return SystemHealth(
            overall_status=False,
            components=[
                ComponentHealth(
                    component="system",
                    status=False,
                    error=str(e)
                )
            ]
        )


@router.get("/detailed", response_model=SystemInfo)
async def detailed_system_info():
    """Detailed system information including all providers and configuration"""
    try:
        return await get_system_info()
    except Exception as e:
        logger.error(f"Failed to get system info: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/providers", response_model=Dict[str, List[str]])
async def get_available_providers():
    """Get all available providers for each component type"""
    try:
        return {
            "llm": get_available_llm_providers(),
            "embedding": get_available_embedding_providers(),
            "vector_store": get_available_vector_stores(),
            "database": get_available_databases()
        }
    except Exception as e:
        logger.error(f"Failed to get available providers: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/providers/status", response_model=List[ProviderStatus])
async def get_provider_status():
    """Get detailed status of all configured providers"""
    try:
        container = get_container()
        health_status = await container.health_check()
        
        provider_statuses = []
        
        # LLM Provider Status
        try:
            llm_factory = container.llm_factory()
            llm_service = llm_factory.create_llm(settings.llm_provider)
            
            provider_statuses.append(ProviderStatus(
                provider=settings.llm_provider,
                type="llm",
                available=True,
                configuration_valid=True,
                metadata={
                    "model": getattr(llm_service, 'model_name', 'unknown'),
                    "provider_class": type(llm_service).__name__
                }
            ))
        except Exception as e:
            provider_statuses.append(ProviderStatus(
                provider=settings.llm_provider,
                type="llm",
                available=False,
                configuration_valid=False,
                error=str(e)
            ))
        
        # Embedding Provider Status
        try:
            embedding_factory = container.embedding_factory()
            embedding_service = embedding_factory.create_embedding_service(settings.embedding_provider)
            
            provider_statuses.append(ProviderStatus(
                provider=settings.embedding_provider,
                type="embedding",
                available=True,
                configuration_valid=True,
                metadata={
                    "dimension": embedding_service.get_dimension(),
                    "provider_class": type(embedding_service).__name__
                }
            ))
        except Exception as e:
            provider_statuses.append(ProviderStatus(
                provider=settings.embedding_provider,
                type="embedding",
                available=False,
                configuration_valid=False,
                error=str(e)
            ))
        
        # Vector Store Status
        try:
            vector_store = container.vector_store()
            stats = await vector_store.get_collection_stats()
            
            provider_statuses.append(ProviderStatus(
                provider=settings.vector_store_type,
                type="vector_store",
                available=health_status.get("vector_store", False),
                configuration_valid=True,
                metadata=stats
            ))
        except Exception as e:
            provider_statuses.append(ProviderStatus(
                provider=settings.vector_store_type,
                type="vector_store",
                available=False,
                configuration_valid=False,
                error=str(e)
            ))
        
        # Database Status  
        try:
            db_adapter = container.database_adapter()
            
            provider_statuses.append(ProviderStatus(
                provider=settings.database_type,
                type="database",
                available=health_status.get("database", False),
                configuration_valid=True,
                metadata={
                    "adapter_class": type(db_adapter).__name__,
                    "url": settings.get_database_url()[:20] + "..." if settings.get_database_url() else None
                }
            ))
        except Exception as e:
            provider_statuses.append(ProviderStatus(
                provider=settings.database_type,
                type="database",
                available=False,
                configuration_valid=False,
                error=str(e)
            ))
        
        return provider_statuses
        
    except Exception as e:
        logger.error(f"Failed to get provider status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/configuration", response_model=SystemConfiguration)
async def get_system_configuration():
    """Get current system configuration"""
    try:
        return SystemConfiguration(
            llm_provider=settings.llm_provider,
            embedding_provider=settings.embedding_provider,
            vector_store_type=settings.vector_store_type,
            database_type=settings.database_type,
            retrieval_mode=settings.retrieval_mode if hasattr(settings, 'retrieval_mode') else "similarity",
            chunking_strategy=settings.chunking_strategy if hasattr(settings, 'chunking_strategy') else "fixed_size",
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            max_chunks_returned=settings.max_chunks_returned,
            similarity_threshold=settings.similarity_threshold
        )
    except Exception as e:
        logger.error(f"Failed to get system configuration: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/configuration/validate")
async def validate_system_configuration():
    """Validate current system configuration"""
    try:
        errors = validate_configuration()
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": [],
            "configuration": {
                "llm_provider": settings.llm_provider,
                "embedding_provider": settings.embedding_provider,
                "vector_store_type": settings.vector_store_type,
                "database_type": settings.database_type
            }
        }
    except Exception as e:
        logger.error(f"Configuration validation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/performance", response_model=PerformanceMetrics)
async def get_performance_metrics():
    """Get system performance metrics"""
    try:
        # This would be populated by actual performance tracking
        # For now, return mock data
        container = get_container()
        
        # Try to get metrics from chat service if available
        try:
            chat_service = container.chat_service()
            metrics = chat_service.get_performance_metrics()
            
            return PerformanceMetrics(
                total_requests=metrics.get("total_requests", 0),
                successful_requests=metrics.get("total_requests", 0),  # Assuming all successful for now
                failed_requests=0,
                avg_response_time=metrics.get("avg_response_time", 0.0),
                avg_tokens_per_request=metrics.get("avg_tokens_per_request", 0.0),
                provider_usage={
                    settings.llm_provider: metrics.get("total_requests", 0)
                },
                error_rates={}
            )
        except:
            return PerformanceMetrics()
            
    except Exception as e:
        logger.error(f"Failed to get performance metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/uptime")
async def get_uptime():
    """Get system uptime information"""
    try:
        # This would be calculated from actual startup time
        # For now, return a placeholder
        return {
            "uptime": "0h 0m 0s",
            "started_at": datetime.utcnow().isoformat(),
            "version": "2.0.0",
            "environment": "development" if settings.debug else "production"
        }
    except Exception as e:
        logger.error(f"Failed to get uptime: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/test-providers")
async def test_providers():
    """Test all configured providers"""
    try:
        container = get_container()
        test_results = {}
        
        # Test LLM Provider
        try:
            llm_service = container.llm_service()
            start_time = time.time()
            
            test_response = await llm_service.generate_response([
                {"role": "user", "content": "Hello, this is a test message."}
            ])
            
            response_time = time.time() - start_time
            
            test_results["llm"] = {
                "provider": settings.llm_provider,
                "status": "success",
                "response_time": response_time,
                "response_length": len(test_response),
                "response_preview": test_response[:100] + "..." if len(test_response) > 100 else test_response
            }
        except Exception as e:
            test_results["llm"] = {
                "provider": settings.llm_provider,
                "status": "failed",
                "error": str(e)
            }
        
        # Test Embedding Provider
        try:
            embedding_service = container.embedding_service()
            start_time = time.time()
            
            test_embedding = await embedding_service.embed_text("This is a test text for embedding.")
            
            response_time = time.time() - start_time
            
            test_results["embedding"] = {
                "provider": settings.embedding_provider,
                "status": "success",
                "response_time": response_time,
                "dimension": len(test_embedding),
                "sample_values": test_embedding[:5] if len(test_embedding) > 5 else test_embedding
            }
        except Exception as e:
            test_results["embedding"] = {
                "provider": settings.embedding_provider,
                "status": "failed",
                "error": str(e)
            }
        
        # Test Vector Store
        try:
            vector_store = container.vector_store()
            start_time = time.time()
            
            stats = await vector_store.get_collection_stats()
            
            response_time = time.time() - start_time
            
            test_results["vector_store"] = {
                "provider": settings.vector_store_type,
                "status": "success",
                "response_time": response_time,
                "stats": stats
            }
        except Exception as e:
            test_results["vector_store"] = {
                "provider": settings.vector_store_type,
                "status": "failed",
                "error": str(e)
            }
        
        # Test Database
        try:
            db_adapter = container.database_adapter()
            start_time = time.time()
            
            health = await db_adapter.health_check()
            
            response_time = time.time() - start_time
            
            test_results["database"] = {
                "provider": settings.database_type,
                "status": "success" if health else "failed",
                "response_time": response_time,
                "health": health
            }
        except Exception as e:
            test_results["database"] = {
                "provider": settings.database_type,
                "status": "failed",
                "error": str(e)
            }
        
        # Calculate overall status
        overall_status = all(
            result.get("status") == "success" 
            for result in test_results.values()
        )
        
        return {
            "overall_status": "success" if overall_status else "partial_failure",
            "timestamp": datetime.utcnow().isoformat(),
            "test_results": test_results
        }
        
    except Exception as e:
        logger.error(f"Provider testing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs/recent")
async def get_recent_logs(lines: int = 100):
    """Get recent application logs"""
    try:
        import os
        from pathlib import Path
        
        logs_dir = Path("logs")
        if not logs_dir.exists():
            return {"logs": [], "message": "No logs directory found"}
        
        log_file = logs_dir / "rag_llm_template.log"
        if not log_file.exists():
            return {"logs": [], "message": "No log file found"}
        
        # Read last N lines from log file
        with open(log_file, 'r') as f:
            log_lines = f.readlines()
        
        recent_logs = log_lines[-lines:] if len(log_lines) > lines else log_lines
        
        return {
            "logs": [line.strip() for line in recent_logs],
            "total_lines": len(log_lines),
            "returned_lines": len(recent_logs),
            "log_file": str(log_file)
        }
        
    except Exception as e:
        logger.error(f"Failed to get recent logs: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/version")
async def get_version_info():
    """Get application version information"""
    return {
        "version": "2.0.0",
        "name": "RAG LLM Template Enhanced",
        "description": "Multi-Provider RAG Application with LangChain Integration",
        "features": [
            "Multi-LLM Support (Azure OpenAI, OpenAI, Anthropic, Google, Ollama)",
            "Multiple Embedding Providers (Local, OpenAI, Google, Cohere, etc.)",
            "Pluggable Vector Stores (ChromaDB, Pinecone, Weaviate, Qdrant)",
            "Multiple Database Options (PostgreSQL, MySQL, SQLite, MongoDB)",
            "LangChain Integration with Advanced Retrieval",
            "Plug-and-Play Configuration",
            "Multi-Tenant Support"
        ],
        "current_configuration": {
            "llm_provider": settings.llm_provider,
            "embedding_provider": settings.embedding_provider,
            "vector_store": settings.vector_store_type,
            "database": settings.database_type
        }
    }
