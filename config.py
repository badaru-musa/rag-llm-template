from typing import Optional, List, Dict, Any
from pydantic_settings import BaseSettings
from pydantic import Field
import os


class Settings(BaseSettings):
    # Application Settings
    app_name: str = Field(default="RAG-LLM-Template", env="APP_NAME")
    app_version: str = Field(default="2.0.0", env="APP_VERSION")
    debug: bool = Field(default=True, env="DEBUG")
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="PORT")

    # Database Configuration - Multiple Options
    database_type: str = Field(default="postgresql", env="DATABASE_TYPE")  # postgresql, mysql, sqlite, mongodb
    database_url: str = Field(env="DATABASE_URL")
    redis_url: str = Field(env="REDIS_URL")
    
    # Database-specific settings
    postgres_url: Optional[str] = Field(default=None, env="POSTGRES_URL")
    mysql_url: Optional[str] = Field(default=None, env="MYSQL_URL")
    sqlite_path: str = Field(default="./data/db/app.db", env="SQLITE_PATH")
    mongodb_url: Optional[str] = Field(default=None, env="MONGODB_URL")
    mongodb_database: str = Field(default="ragllm", env="MONGODB_DATABASE")

    # Vector Store Configuration - Multiple Options
    vector_store_type: str = Field(default="chromadb", env="VECTOR_STORE_TYPE")  # chromadb, pinecone, weaviate, faiss, qdrant
    vector_collection_name: str = Field(default="documents", env="VECTOR_COLLECTION_NAME")
    vector_persist_directory: str = Field(default="./data/vector_store", env="VECTOR_PERSIST_DIRECTORY")
    
    # ChromaDB Configuration
    chroma_host: str = Field(default="localhost", env="CHROMA_HOST")
    chroma_port: int = Field(default=8000, env="CHROMA_PORT")
    
    # Pinecone Configuration
    pinecone_api_key: Optional[str] = Field(default=None, env="PINECONE_API_KEY")
    pinecone_environment: Optional[str] = Field(default=None, env="PINECONE_ENVIRONMENT")
    pinecone_index_name: str = Field(default="rag-documents", env="PINECONE_INDEX_NAME")
    
    # Weaviate Configuration
    weaviate_url: Optional[str] = Field(default=None, env="WEAVIATE_URL")
    weaviate_api_key: Optional[str] = Field(default=None, env="WEAVIATE_API_KEY")
    weaviate_class_name: str = Field(default="Document", env="WEAVIATE_CLASS_NAME")
    
    # Qdrant Configuration
    qdrant_url: Optional[str] = Field(default=None, env="QDRANT_URL")
    qdrant_api_key: Optional[str] = Field(default=None, env="QDRANT_API_KEY")
    qdrant_collection_name: str = Field(default="documents", env="QDRANT_COLLECTION_NAME")

    # LLM Provider Configuration (LangChain-based)
    llm_provider: str = Field(default="azure_openai", env="LLM_PROVIDER")

    # Azure OpenAI Configuration
    azure_openai_api_key: Optional[str] = Field(default=None, env="AZURE_OPENAI_API_KEY")
    azure_openai_endpoint: Optional[str] = Field(default=None, env="AZURE_OPENAI_ENDPOINT")
    azure_openai_api_version: str = Field(default="2023-12-01-preview", env="AZURE_OPENAI_API_VERSION")
    azure_openai_deployment_name: Optional[str] = Field(default=None, env="AZURE_OPENAI_DEPLOYMENT_NAME")
    azure_openai_model_name: str = Field(default="gpt-4", env="AZURE_OPENAI_MODEL_NAME")

    # OpenAI Configuration
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4-turbo-preview", env="OPENAI_MODEL")

    # Anthropic Configuration
    anthropic_api_key: Optional[str] = Field(default=None, env="ANTHROPIC_API_KEY")
    anthropic_model: str = Field(default="claude-3-sonnet-20240229", env="ANTHROPIC_MODEL")

    # Google Configuration
    google_api_key: Optional[str] = Field(default=None, env="GOOGLE_API_KEY")
    google_model: str = Field(default="gemini-pro", env="GOOGLE_MODEL")
    
    # Ollama Configuration
    ollama_base_url: str = Field(default="http://localhost:11434", env="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="llama2", env="OLLAMA_MODEL")

    # Embedding Configuration - Enhanced with Multiple Providers
    embedding_provider: str = Field(default="local", env="EMBEDDING_PROVIDER")  # local, openai, azure_openai, google, anthropic, ollama, cohere
    embedding_dimension: int = Field(default=384, env="EMBEDDING_DIMENSION")
    
    # Local Embedding Configuration
    local_embedding_model: str = Field(default="sentence-transformers/all-MiniLM-L6-v2", env="LOCAL_EMBEDDING_MODEL")
    
    # OpenAI Embedding Configuration
    openai_embedding_model: str = Field(default="text-embedding-ada-002", env="OPENAI_EMBEDDING_MODEL")
    openai_embedding_dimension: int = Field(default=1536, env="OPENAI_EMBEDDING_DIMENSION")
    
    # Azure OpenAI Embedding Configuration
    azure_embedding_deployment_name: Optional[str] = Field(default=None, env="AZURE_EMBEDDING_DEPLOYMENT_NAME")
    azure_embedding_model_name: str = Field(default="text-embedding-ada-002", env="AZURE_EMBEDDING_MODEL_NAME")
    
    # Google Embedding Configuration
    google_embedding_model: str = Field(default="models/embedding-001", env="GOOGLE_EMBEDDING_MODEL")
    google_embedding_dimension: int = Field(default=768, env="GOOGLE_EMBEDDING_DIMENSION")
    
    # Ollama Embedding Configuration
    ollama_embedding_model: str = Field(default="nomic-embed-text", env="OLLAMA_EMBEDDING_MODEL")
    ollama_embedding_dimension: int = Field(default=768, env="OLLAMA_EMBEDDING_DIMENSION")
    
    # Cohere Embedding Configuration
    cohere_api_key: Optional[str] = Field(default=None, env="COHERE_API_KEY")
    cohere_embedding_model: str = Field(default="embed-english-v3.0", env="COHERE_EMBEDDING_MODEL")
    cohere_embedding_dimension: int = Field(default=1024, env="COHERE_EMBEDDING_DIMENSION")

    # RAG Configuration
    use_vector_search: bool = Field(default=True, env="USE_VECTOR_SEARCH")
    max_chunks_returned: int = Field(default=5, env="MAX_CHUNKS_RETURNED")
    chunk_size: int = Field(default=1000, env="CHUNK_SIZE")
    chunk_overlap: int = Field(default=200, env="CHUNK_OVERLAP")
    similarity_threshold: float = Field(default=0.7, env="SIMILARITY_THRESHOLD")

    # Authentication
    secret_key: str = Field(env="SECRET_KEY")
    algorithm: str = Field(default="HS256", env="ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")

    # File Upload
    max_file_size: int = Field(default=10485760, env="MAX_FILE_SIZE")  # 10MB
    allowed_extensions: List[str] = Field(default=[".pdf", ".txt", ".docx", ".md"], env="ALLOWED_EXTENSIONS")

    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        env="LOG_FORMAT"
    )

    # LangChain Configuration
    langchain_verbose: bool = Field(default=False, env="LANGCHAIN_VERBOSE")
    langchain_cache: bool = Field(default=True, env="LANGCHAIN_CACHE")
    
    class Config:
        env_file = ".env"
        case_sensitive = False

    def get_database_url(self) -> str:
        """Get the appropriate database URL based on database type"""
        if self.database_type == "postgresql":
            return self.postgres_url or self.database_url
        elif self.database_type == "mysql":
            return self.mysql_url or self.database_url
        elif self.database_type == "sqlite":
            return f"sqlite+aiosqlite:///{self.sqlite_path}"
        elif self.database_type == "mongodb":
            return self.mongodb_url or self.database_url
        else:
            return self.database_url

    def get_embedding_dimension(self) -> int:
        """Get the appropriate embedding dimension based on provider"""
        dimension_map = {
            "local": self.embedding_dimension,
            "openai": self.openai_embedding_dimension,
            "azure_openai": self.openai_embedding_dimension,
            "google": self.google_embedding_dimension,
            "ollama": self.ollama_embedding_dimension,
            "cohere": self.cohere_embedding_dimension,
        }
        return dimension_map.get(self.embedding_provider, self.embedding_dimension)


# Global settings instance
settings = Settings()
