"""
RAG LLM Template v2.0 - Enhanced Multi-Provider Architecture
Main application package with comprehensive AI provider support
"""

__version__ = "2.0.0"
__description__ = "Enhanced RAG LLM Template with Multi-Provider Support and LangChain Integration"

from . import (
    auth,
    db,
    embeddings,
    enums,
    generation,
    ingestion,
    retrieval,
    views,
    dependencies,
    exceptions,
    logger,
    schema
)

__all__ = [
    # Modules
    "auth",
    "db", 
    "embeddings",
    "enums",
    "generation",
    "ingestion",
    "retrieval",
    "views",
    
    # Core components
    "dependencies",
    "exceptions",
    "logger",
    "schema"
]

# Version info
VERSION_INFO = {
    "version": __version__,
    "description": __description__,
    "features": [
        "Multi-LLM Support (Azure OpenAI, OpenAI, Anthropic, Google, Ollama)",
        "Multiple Embedding Providers (Local, OpenAI, Google, Cohere, etc.)",
        "Pluggable Vector Stores (ChromaDB, Pinecone, Weaviate, Qdrant)",
        "Multiple Database Options (PostgreSQL, MySQL, SQLite, MongoDB)",
        "LangChain Integration with Advanced Retrieval",
        "Plug-and-Play Configuration",
        "Multi-Tenant Support"
    ],
    "supported_providers": {
        "llm": ["azure_openai", "openai", "anthropic", "google", "ollama", "local"],
        "embedding": ["local", "openai", "azure_openai", "google", "ollama", "cohere", "anthropic"],
        "vector_store": ["chromadb", "pinecone", "weaviate", "qdrant"],
        "database": ["postgresql", "mysql", "sqlite", "mongodb"]
    }
}

def get_version_info():
    """Get version and feature information"""
    return VERSION_INFO
