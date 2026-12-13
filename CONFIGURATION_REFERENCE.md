# Configuration Reference - RAG LLM Template v2.0

Complete reference for all configuration options in the enhanced RAG LLM Template with multi-provider support.

## 📋 **Configuration Overview**

The RAG LLM Template v2.0 uses environment variables for configuration, providing a flexible and secure way to manage settings across different deployment environments.

### **Configuration Hierarchy**
1. **Environment Variables** (highest priority)
2. **.env file** (local development)
3. **Default values** (fallback)

## 🏗️ **Application Settings**

### **Basic Application Configuration**
```bash
# Application Identity
APP_NAME=RAG-LLM-Template-Enhanced          # Application name
APP_VERSION=2.0.0                           # Version identifier
DEBUG=True                                  # Enable debug mode (True/False)

# Server Configuration
HOST=0.0.0.0                               # Bind address (0.0.0.0 for all interfaces)
PORT=8000                                   # Port to listen on
```

**Values:**
- `APP_NAME`: String, used in logs and API responses
- `APP_VERSION`: String, semantic version (e.g., "2.0.0")
- `DEBUG`: Boolean, enables detailed logging and auto-reload
- `HOST`: IP address, use "127.0.0.1" for localhost only
- `PORT`: Integer, 1-65535, commonly 8000 or 8080

## 🗄️ **Database Configuration**

### **Database Type Selection**
```bash
DATABASE_TYPE=postgresql                    # Database backend to use
```

**Supported Values:**
- `postgresql` - PostgreSQL (recommended for production)
- `mysql` - MySQL/MariaDB
- `sqlite` - SQLite (good for development)
- `mongodb` - MongoDB (NoSQL option)

### **Connection Strings**
```bash
# Primary connection (used if specific URLs not provided)
DATABASE_URL=postgresql://postgres:password@localhost:5432/ragllm

# Redis for caching
REDIS_URL=redis://localhost:6379/0
```

### **PostgreSQL Specific**
```bash
POSTGRES_URL=postgresql://username:password@host:port/database
```

**Format:** `postgresql://[user[:password]@][host][:port][/database]`

### **MySQL Specific**
```bash
MYSQL_URL=mysql://username:password@host:port/database
```

**Format:** `mysql://[user[:password]@][host][:port][/database]`

### **SQLite Specific**
```bash
SQLITE_PATH=./data/db/app.db               # File path for SQLite database
```

**Path Requirements:**
- Directory must be writable
- Relative paths from application root
- Auto-creates directory structure

### **MongoDB Specific**
```bash
MONGODB_URL=mongodb://localhost:27017/
MONGODB_DATABASE=ragllm                    # Database name within MongoDB
```

**Format:** `mongodb://[username:password@]host[:port][/database]`

## 📊 **Vector Store Configuration**

### **Vector Store Selection**
```bash
VECTOR_STORE_TYPE=chromadb                  # Vector database to use
VECTOR_COLLECTION_NAME=documents            # Collection/index name
VECTOR_PERSIST_DIRECTORY=./data/vector_store # Data storage path
```

**Supported Types:**
- `chromadb` - Self-hosted, easy setup
- `pinecone` - Managed, scalable
- `weaviate` - Advanced features, GraphQL
- `qdrant` - High performance, Rust-based

### **ChromaDB Configuration**
```bash
CHROMA_HOST=localhost                       # ChromaDB server host
CHROMA_PORT=8000                           # ChromaDB server port
```

**Default Settings:**
- Host: localhost (for development)
- Port: 8000 (ChromaDB default)
- Auto-starts embedded mode if server not available

### **Pinecone Configuration**
```bash
PINECONE_API_KEY=your_pinecone_api_key     # Pinecone API key
PINECONE_ENVIRONMENT=your_environment       # Pinecone environment
PINECONE_INDEX_NAME=rag-documents          # Index name
```

**Requirements:**
- API key from Pinecone dashboard
- Environment from Pinecone project settings
- Index dimension must match embedding dimension

### **Weaviate Configuration**
```bash
WEAVIATE_URL=http://localhost:8080         # Weaviate server URL
WEAVIATE_API_KEY=your_weaviate_api_key     # API key (if auth enabled)
WEAVIATE_CLASS_NAME=Document               # Class name for documents
```

**Connection Options:**
- Local: http://localhost:8080
- Cloud: https://your-cluster.weaviate.network
- API key optional for local instances

### **Qdrant Configuration**
```bash
QDRANT_URL=http://localhost:6333           # Qdrant server URL
QDRANT_API_KEY=your_qdrant_api_key         # API key (if auth enabled)
QDRANT_COLLECTION_NAME=documents           # Collection name
```

## 🤖 **LLM Provider Configuration**

### **Provider Selection**
```bash
LLM_PROVIDER=azure_openai                  # LLM service to use
```

**Supported Providers:**
- `azure_openai` - Azure OpenAI Service (recommended for enterprise)
- `openai` - OpenAI API directly
- `anthropic` - Anthropic Claude
- `google` - Google Gemini
- `ollama` - Local models via Ollama
- `local` - Local HuggingFace models

### **Azure OpenAI Configuration**
```bash
AZURE_OPENAI_API_KEY=your_azure_api_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_VERSION=2023-12-01-preview
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4
AZURE_OPENAI_MODEL_NAME=gpt-4
```

**Required Fields:**
- `API_KEY`: From Azure portal
- `ENDPOINT`: Resource endpoint URL
- `DEPLOYMENT_NAME`: Your model deployment name
- `MODEL_NAME`: Underlying model name

### **OpenAI Configuration**
```bash
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4-turbo-preview
```

**Supported Models:**
- `gpt-4-turbo-preview` - Latest GPT-4 Turbo
- `gpt-4` - Standard GPT-4
- `gpt-3.5-turbo` - Faster, cheaper option

### **Anthropic Configuration**
```bash
ANTHROPIC_API_KEY=your_anthropic_api_key
ANTHROPIC_MODEL=claude-3-sonnet-20240229
```

**Supported Models:**
- `claude-3-opus-20240229` - Most capable
- `claude-3-sonnet-20240229` - Balanced performance
- `claude-3-haiku-20240307` - Fastest, cheapest

### **Google Configuration**
```bash
GOOGLE_API_KEY=your_google_api_key
GOOGLE_MODEL=gemini-pro
```

**Supported Models:**
- `gemini-pro` - Standard Gemini Pro
- `gemini-pro-vision` - Multimodal support

### **Ollama Configuration**
```bash
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama2
```

**Popular Models:**
- `llama2` - Meta Llama 2
- `codellama` - Code-specialized
- `mistral` - Mistral 7B
- `dolphin-mixtral` - Uncensored model

## 🧠 **Embedding Configuration**

### **Provider Selection**
```bash
EMBEDDING_PROVIDER=local                    # Embedding service to use
EMBEDDING_DIMENSION=384                     # Default dimension
```

**Supported Providers:**
- `local` - Sentence transformers (default)
- `openai` - OpenAI embeddings
- `azure_openai` - Azure OpenAI embeddings
- `google` - Google embeddings
- `ollama` - Ollama embedding models
- `cohere` - Cohere embeddings
- `anthropic` - Fallback to local (Claude doesn't provide embeddings)

### **Local Embedding Configuration**
```bash
LOCAL_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384
```

**Popular Models:**
- `all-MiniLM-L6-v2` - Fast, good quality (384 dim)
- `all-mpnet-base-v2` - Higher quality (768 dim)
- `all-distilroberta-v1` - Balanced option (768 dim)

### **OpenAI Embedding Configuration**
```bash
OPENAI_EMBEDDING_MODEL=text-embedding-ada-002
OPENAI_EMBEDDING_DIMENSION=1536
```

**Available Models:**
- `text-embedding-ada-002` - Current standard (1536 dim)
- `text-embedding-3-small` - Newer, smaller (1536 dim)
- `text-embedding-3-large` - Newest, largest (3072 dim)

### **Azure OpenAI Embedding Configuration**
```bash
AZURE_EMBEDDING_DEPLOYMENT_NAME=text-embedding-ada-002
AZURE_EMBEDDING_MODEL_NAME=text-embedding-ada-002
```

### **Google Embedding Configuration**
```bash
GOOGLE_EMBEDDING_MODEL=models/embedding-001
GOOGLE_EMBEDDING_DIMENSION=768
```

### **Ollama Embedding Configuration**
```bash
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
OLLAMA_EMBEDDING_DIMENSION=768
```

**Available Models:**
- `nomic-embed-text` - Good general purpose
- `mxbai-embed-large` - High quality

### **Cohere Embedding Configuration**
```bash
COHERE_API_KEY=your_cohere_api_key
COHERE_EMBEDDING_MODEL=embed-english-v3.0
COHERE_EMBEDDING_DIMENSION=1024
```

**Available Models:**
- `embed-english-v3.0` - English optimized
- `embed-multilingual-v3.0` - Multilingual support

## 🔍 **RAG Configuration**

### **Basic RAG Settings**
```bash
USE_VECTOR_SEARCH=True                      # Enable/disable RAG
MAX_CHUNKS_RETURNED=5                       # Number of chunks to retrieve
SIMILARITY_THRESHOLD=0.7                    # Minimum similarity score
```

**Tuning Guidelines:**
- `MAX_CHUNKS_RETURNED`: 3-10, more chunks = more context but slower
- `SIMILARITY_THRESHOLD`: 0.5-0.9, higher = more precise but fewer results

### **Document Processing**
```bash
CHUNK_SIZE=1000                            # Characters per chunk
CHUNK_OVERLAP=200                          # Overlap between chunks
```

**Optimization:**
- **Small chunks** (500-800): Better precision, more results
- **Large chunks** (1200-2000): Better context, fewer results
- **Overlap**: 10-25% of chunk size

### **Advanced RAG Settings**
```bash
RETRIEVAL_MODE=similarity                   # Retrieval strategy
CHUNKING_STRATEGY=fixed_size               # Chunking method
```

**Retrieval Modes:**
- `similarity` - Standard cosine similarity
- `mmr` - Maximal Marginal Relevance (diversity)
- `similarity_score_threshold` - Score-based filtering
- `top_k` - Simple top-k retrieval

**Chunking Strategies:**
- `fixed_size` - Fixed character count
- `sentence` - Sentence boundary aware
- `paragraph` - Paragraph boundary aware
- `semantic` - Semantic boundary detection
- `recursive` - Hierarchical splitting

## 🔒 **Security Configuration**

### **Authentication**
```bash
SECRET_KEY=your-super-secret-key           # JWT signing key
ALGORITHM=HS256                            # JWT algorithm
ACCESS_TOKEN_EXPIRE_MINUTES=30             # Token expiration
```

**Security Requirements:**
- `SECRET_KEY`: 32+ characters, cryptographically secure
- `ALGORITHM`: HS256 recommended, RS256 for distributed systems
- `ACCESS_TOKEN_EXPIRE_MINUTES`: Balance security vs UX

### **File Upload Security**
```bash
MAX_FILE_SIZE=10485760                     # Max file size in bytes (10MB)
ALLOWED_EXTENSIONS=.pdf,.txt,.docx,.md,.html,.xml,.csv,.json
```

**File Size Guidelines:**
- Development: 10MB (10485760 bytes)
- Production: 50MB+ depending on needs
- Consider memory usage for processing

## 📝 **Logging Configuration**

### **Log Settings**
```bash
LOG_LEVEL=INFO                             # Logging level
LOG_FORMAT=%(asctime)s - %(name)s - %(levelname)s - %(message)s
```

**Log Levels:**
- `DEBUG` - Detailed debugging information
- `INFO` - General information (recommended)
- `WARNING` - Warning messages only
- `ERROR` - Error messages only
- `CRITICAL` - Critical errors only

## 🔗 **LangChain Configuration**

### **LangChain Settings**
```bash
LANGCHAIN_VERBOSE=False                    # Enable LangChain debug logs
LANGCHAIN_CACHE=True                       # Enable LangChain caching
```

**Performance Impact:**
- `VERBOSE=True`: Detailed logs but slower performance
- `CACHE=True`: Better performance, some memory usage

## 🌐 **Environment-Specific Configurations**

### **Development Environment**
```bash
# .env.development
DEBUG=True
LOG_LEVEL=DEBUG
LANGCHAIN_VERBOSE=True

# Use local/free services
DATABASE_TYPE=sqlite
VECTOR_STORE_TYPE=chromadb
LLM_PROVIDER=ollama
EMBEDDING_PROVIDER=local
```

### **Staging Environment**
```bash
# .env.staging
DEBUG=False
LOG_LEVEL=INFO

# Mix of local and cloud services
DATABASE_TYPE=postgresql
VECTOR_STORE_TYPE=chromadb
LLM_PROVIDER=openai
EMBEDDING_PROVIDER=openai
```

### **Production Environment**
```bash
# .env.production
DEBUG=False
LOG_LEVEL=WARNING

# Managed services for reliability
DATABASE_TYPE=postgresql
VECTOR_STORE_TYPE=pinecone
LLM_PROVIDER=azure_openai
EMBEDDING_PROVIDER=openai

# Enhanced security
ACCESS_TOKEN_EXPIRE_MINUTES=15
MAX_FILE_SIZE=52428800  # 50MB
```

## 🔧 **Advanced Configuration**

### **Performance Tuning**
```bash
# Batch processing settings
BATCH_SIZE=100
MAX_CONCURRENT_REQUESTS=10
CACHE_TTL=3600

# Connection pooling
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=30
DB_POOL_TIMEOUT=30
```

### **Feature Toggles**
```bash
# Optional features
ENABLE_ANALYTICS=True
ENABLE_MONITORING=True
ENABLE_RATE_LIMITING=True
ENABLE_MULTI_TENANT=False
```

### **Multi-Tenant Configuration**
```bash
# Multi-tenant settings (if enabled)
DEFAULT_TENANT_LLM_PROVIDER=azure_openai
DEFAULT_TENANT_EMBEDDING_PROVIDER=openai
TENANT_ISOLATION_LEVEL=strict
```

## 📊 **Configuration Validation**

### **Built-in Validation**
The application validates configuration on startup:

```bash
# Check configuration
python -c "from app.dependencies import validate_configuration; print(validate_configuration())"

# Get system info
curl http://localhost:8000/health/detailed
```

### **Common Validation Errors**
- **Missing API Keys**: Ensure required keys are set for chosen providers
- **Invalid URLs**: Check database and service URLs
- **Dimension Mismatch**: Embedding dimensions must match vector store
- **Permission Issues**: File paths must be writable

## 🎯 **Configuration Best Practices**

### **Security Best Practices**
1. **Never commit API keys** to version control
2. **Use strong secret keys** (32+ characters)
3. **Rotate keys regularly** in production
4. **Use environment-specific configs**
5. **Limit file upload sizes** appropriately

### **Performance Best Practices**
1. **Choose optimal chunk sizes** for your use case
2. **Use managed services** in production
3. **Enable caching** for better performance
4. **Monitor token usage** for cost optimization
5. **Tune similarity thresholds** based on quality needs

### **Reliability Best Practices**
1. **Use redundant providers** for fallback
2. **Configure appropriate timeouts**
3. **Enable comprehensive logging**
4. **Monitor system health**
5. **Plan for scaling** early

## 🚀 **Quick Start Configurations**

### **Local Development (Free)**
```bash
DATABASE_TYPE=sqlite
VECTOR_STORE_TYPE=chromadb
LLM_PROVIDER=ollama
EMBEDDING_PROVIDER=local
DEBUG=True
```

### **Cloud Development (Budget)**
```bash
DATABASE_TYPE=postgresql
VECTOR_STORE_TYPE=chromadb
LLM_PROVIDER=openai
EMBEDDING_PROVIDER=openai
OPENAI_API_KEY=your_key
```

### **Production (Enterprise)**
```bash
DATABASE_TYPE=postgresql
VECTOR_STORE_TYPE=pinecone
LLM_PROVIDER=azure_openai
EMBEDDING_PROVIDER=azure_openai
# All API keys configured
DEBUG=False
LOG_LEVEL=WARNING
```

This configuration reference should help you optimize your RAG LLM Template v2.0 deployment for your specific needs and environment.
