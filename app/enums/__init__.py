from enum import Enum


class LLMProvider(str, Enum):
    """LLM Provider enumeration"""
    AZURE_OPENAI = "azure_openai"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    OLLAMA = "ollama"
    LOCAL = "local"


class EmbeddingProvider(str, Enum):
    """Embedding Provider enumeration"""
    LOCAL = "local"
    OPENAI = "openai"
    AZURE_OPENAI = "azure_openai"
    GOOGLE = "google"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    COHERE = "cohere"


class VectorStoreType(str, Enum):
    """Vector Store Type enumeration"""
    CHROMADB = "chromadb"
    PINECONE = "pinecone"
    WEAVIATE = "weaviate"
    FAISS = "faiss"
    QDRANT = "qdrant"


class DatabaseType(str, Enum):
    """Database Type enumeration"""
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    MONGODB = "mongodb"


class DocumentStatus(str, Enum):
    """Document processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ChatRole(str, Enum):
    """Chat message roles"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class FileType(str, Enum):
    """Supported file types"""
    PDF = "pdf"
    TXT = "txt"
    DOCX = "docx"
    MD = "md"
    HTML = "html"
    XML = "xml"
    CSV = "csv"
    JSON = "json"


class UserRole(str, Enum):
    """User roles"""
    ADMIN = "admin"
    USER = "user"
    VIEWER = "viewer"


class RetrievalMode(str, Enum):
    """Retrieval modes for RAG"""
    SIMILARITY = "similarity"
    MMR = "mmr"  # Maximal Marginal Relevance
    SIMILARITY_SCORE_THRESHOLD = "similarity_score_threshold"
    TOP_K = "top_k"


class ChunkingStrategy(str, Enum):
    """Text chunking strategies"""
    FIXED_SIZE = "fixed_size"
    SENTENCE = "sentence"
    PARAGRAPH = "paragraph"
    SEMANTIC = "semantic"
    RECURSIVE = "recursive"
