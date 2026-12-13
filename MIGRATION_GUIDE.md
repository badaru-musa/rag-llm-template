# Migration Guide: RAG LLM Template v1.0 → v2.0

This guide will help you migrate from RAG LLM Template v1.0 to the enhanced v2.0 with multi-provider support and LangChain integration.

## 🚀 **What's New in v2.0**

### **Major Enhancements**
- **🤖 Extended LLM Support**: Google Gemini, Ollama (local models), enhanced Anthropic integration
- **🧠 Multiple Embedding Providers**: Google, Ollama, Cohere, Anthropic (fallback), + existing providers
- **🗄️ Pluggable Databases**: PostgreSQL, MySQL, SQLite, MongoDB - switch via config
- **📊 Multiple Vector Stores**: ChromaDB, Pinecone, Weaviate, Qdrant - plug-and-play
- **🔗 LangChain Integration**: Advanced retrieval strategies, composable pipelines, MMR support
- **🔧 True Plug-and-Play**: Change entire stack via environment variables

## 📋 **Migration Checklist**

### **Phase 1: Preparation**
- [ ] **Backup your current data** (database, uploaded files, vector store)
- [ ] **Review current configuration** and document your API keys
- [ ] **Test current functionality** to ensure everything works before migration
- [ ] **Note custom modifications** you've made to the template

### **Phase 2: Environment Setup**
- [ ] **Update Python dependencies** from new requirements.txt
- [ ] **Update environment variables** using new .env format
- [ ] **Choose new providers** (optional) - can keep existing setup
- [ ] **Update Docker configuration** if using containers

### **Phase 3: Data Migration**
- [ ] **Migrate database schema** using provided migration scripts
- [ ] **Migrate vector store data** if changing vector store types
- [ ] **Update file paths** and storage locations
- [ ] **Migrate user authentication** data

### **Phase 4: Testing & Validation**
- [ ] **Test all endpoints** to ensure functionality
- [ ] **Verify document processing** with sample files
- [ ] **Test chat functionality** with RAG
- [ ] **Validate new features** like advanced retrieval

## 🔄 **Automated Migration Script**

We provide an automated migration script to help with the transition:

```bash
# Run the migration script
python migrate_v1_to_v2.py

# Or use the setup script for fresh installations
python setup.py
```

## 📝 **Step-by-Step Migration**

### **Step 1: Backup Current Installation**

```bash
# Backup your current installation
cp -r /path/to/rag-llm-template /path/to/rag-llm-template-v1-backup

# Backup database (if using PostgreSQL)
pg_dump ragllm > ragllm_backup.sql

# Backup vector store data
cp -r ./data/chroma_db ./data/chroma_db_backup
```

### **Step 2: Update Dependencies**

```bash
# Install new dependencies
pip install -r requirements.txt

# If you encounter conflicts, create a new virtual environment
python -m venv ragllm-v2
source ragllm-v2/bin/activate  # On Windows: ragllm-v2\Scripts\activate
pip install -r requirements.txt
```

### **Step 3: Configuration Migration**

#### **Old .env Format (v1.0)**
```bash
# Basic configuration
DATABASE_URL=postgresql://postgres:password@localhost:5432/ragllm
OPENAI_API_KEY=your_openai_key
AZURE_OPENAI_API_KEY=your_azure_key
AZURE_OPENAI_ENDPOINT=your_endpoint
CHROMA_PERSIST_DIRECTORY=./data/chroma_db
```

#### **New .env Format (v2.0)**
```bash
# Enhanced multi-provider configuration
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql://postgres:password@localhost:5432/ragllm

# LLM Provider Selection
LLM_PROVIDER=azure_openai
AZURE_OPENAI_API_KEY=your_azure_key
AZURE_OPENAI_ENDPOINT=your_endpoint
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4

# Embedding Provider Selection  
EMBEDDING_PROVIDER=openai
OPENAI_API_KEY=your_openai_key

# Vector Store Selection
VECTOR_STORE_TYPE=chromadb
VECTOR_PERSIST_DIRECTORY=./data/vector_store

# Advanced RAG Settings
RETRIEVAL_MODE=similarity
CHUNKING_STRATEGY=fixed_size
```

### **Step 4: Database Schema Migration**

#### **For SQL Databases (PostgreSQL, MySQL, SQLite)**

```python
# Migration script example
from app.db.database_factory import DatabaseFactory
from app.db.models import Base
from config import settings

async def migrate_database():
    # Initialize new database adapter
    adapter = DatabaseFactory.create_adapter(settings)
    await adapter.initialize()
    
    # Create new tables (this won't affect existing data)
    await adapter.create_tables()
    
    # Run specific migrations
    await run_v2_migrations(adapter)

async def run_v2_migrations(adapter):
    """Run v2-specific migrations"""
    # Add new columns to existing tables
    migrations = [
        "ALTER TABLE documents ADD COLUMN IF NOT EXISTS embedding_dimension INTEGER;",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS metadata JSONB DEFAULT '{}';",
        "CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);",
        # Add more migrations as needed
    ]
    
    for migration in migrations:
        try:
            # Execute migration
            # Implementation depends on your database adapter
            pass
        except Exception as e:
            print(f"Migration warning: {e}")
```

### **Step 5: Vector Store Migration**

#### **Same Vector Store (ChromaDB)**
```python
# No migration needed - v2.0 is backward compatible
# Just update the configuration
VECTOR_STORE_TYPE=chromadb
VECTOR_PERSIST_DIRECTORY=./data/vector_store  # Update path if needed
```

#### **Switching Vector Stores**
```python
# Example: ChromaDB to Pinecone migration
async def migrate_vector_store():
    from app.retrieval.vector_store_factory import VectorStoreFactory
    from app.embeddings.embedding_factory import EmbeddingFactory
    
    # Initialize embedding service
    embedding_factory = EmbeddingFactory(settings)
    embedding_service = embedding_factory.create_embedding_service("openai")
    
    # Initialize old and new vector stores
    old_store = VectorStoreFactory.create_vector_store("chromadb", old_settings, embedding_service)
    new_store = VectorStoreFactory.create_vector_store("pinecone", new_settings, embedding_service)
    
    await old_store.initialize()
    await new_store.initialize()
    
    # Get all documents from old store
    # This is a simplified example - actual implementation will vary
    all_documents = await old_store.get_all_documents()
    
    # Add to new store
    if all_documents:
        documents = [doc["content"] for doc in all_documents]
        metadatas = [doc["metadata"] for doc in all_documents]
        ids = [doc["id"] for doc in all_documents]
        
        await new_store.add_documents(documents, metadatas, ids)
    
    print(f"Migrated {len(all_documents)} documents to new vector store")
```

### **Step 6: Update Application Code**

#### **Import Changes**
```python
# OLD (v1.0)
from app.chat.chat_service import ChatService
from app.embeddings.embedding_service import EmbeddingService
from app.vector_store.chroma_store import ChromaVectorStore

# NEW (v2.0)
from app.generation.chat_service import EnhancedChatService
from app.embeddings.embedding_factory import EmbeddingFactory
from app.retrieval.vector_store_factory import VectorStoreFactory
```

#### **Service Initialization Changes**
```python
# OLD (v1.0)
embedding_service = EmbeddingService()
vector_store = ChromaVectorStore()
chat_service = ChatService(llm_service, vector_store)

# NEW (v2.0) 
embedding_factory = EmbeddingFactory(settings)
embedding_service = embedding_factory.create_embedding_service(settings.embedding_provider)

vector_store = VectorStoreFactory.create_vector_store(
    settings.vector_store_type, 
    settings, 
    embedding_service
)

chat_service = EnhancedChatService(llm_service, document_retriever)
```

### **Step 7: Configuration Updates**

#### **New Features Configuration**
```bash
# Add these new settings to your .env file

# Advanced Retrieval
RETRIEVAL_MODE=mmr
ENABLE_CONTEXTUAL_COMPRESSION=True
ENABLE_MULTI_QUERY=True

# Multiple Chunking Strategies
CHUNKING_STRATEGY=recursive
CHUNK_SIZE=1500
CHUNK_OVERLAP=300

# Enhanced Logging
LOG_LEVEL=INFO
LANGCHAIN_VERBOSE=False

# Multi-tenant Support (if needed)
ENABLE_MULTI_TENANT=False
```

## 🧪 **Testing Your Migration**

### **Basic Functionality Test**
```bash
# Start the application
python main.py

# Test health endpoint
curl http://localhost:8000/health

# Test system info
curl http://localhost:8000/health/detailed

# Test chat functionality
curl -X POST http://localhost:8000/chat/ask \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_token" \
  -d '{"message": "Hello, test message", "use_rag": false}'
```

### **Advanced Features Test**
```bash
# Test provider switching (admin only)
curl -X POST http://localhost:8000/admin/switch-llm-provider \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer admin_token" \
  -d '{"provider": "anthropic"}'

# Test advanced retrieval
curl -X POST http://localhost:8000/chat/ask \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_token" \
  -d '{
    "message": "What information is available?",
    "use_rag": true,
    "retrieval_mode": "mmr",
    "enable_compression": true,
    "max_chunks": 8
  }'
```

## 🚨 **Common Issues & Solutions**

### **Issue 1: Import Errors**
```
ModuleNotFoundError: No module named 'app.chat.chat_service'
```

**Solution**: Update imports to use new module structure
```python
# Change from:
from app.chat.chat_service import ChatService

# To:
from app.generation.chat_service import EnhancedChatService as ChatService
```

### **Issue 2: Configuration Errors**
```
ConfigurationError: LLM provider 'openai' is not properly configured
```

**Solution**: Update environment variables to new format
```bash
# Add provider selection
LLM_PROVIDER=openai
EMBEDDING_PROVIDER=openai

# Ensure API keys are set
OPENAI_API_KEY=your_actual_api_key
```

### **Issue 3: Database Connection Issues**
```
DatabaseError: Failed to connect to database
```

**Solution**: Update database configuration
```bash
# Specify database type
DATABASE_TYPE=postgresql

# Update connection string format
DATABASE_URL=postgresql://user:pass@localhost:5432/ragllm
```

### **Issue 4: Vector Store Compatibility**
```
VectorStoreError: Collection not found
```

**Solution**: Initialize vector store or migrate data
```python
# Initialize new vector store
from app.dependencies import get_container
container = get_container()
await container.init_resources()
```

## 📈 **Performance Optimization After Migration**

### **1. Database Indexing**
```sql
-- Add new indexes for better performance
CREATE INDEX IF NOT EXISTS idx_documents_user_status ON documents(user_id, status);
CREATE INDEX IF NOT EXISTS idx_messages_conversation_created ON chat_messages(conversation_id, created_at);
CREATE INDEX IF NOT EXISTS idx_chunks_document ON document_chunks(document_id);
```

### **2. Vector Store Optimization**
```python
# Optimize vector store settings
VECTOR_STORE_TYPE=pinecone  # For better performance at scale
EMBEDDING_PROVIDER=openai   # High-quality embeddings
SIMILARITY_THRESHOLD=0.8    # Higher precision
```

### **3. LLM Provider Optimization**
```bash
# Use appropriate models for your use case
AZURE_OPENAI_MODEL_NAME=gpt-4-turbo-preview  # Latest model
ANTHROPIC_MODEL=claude-3-sonnet-20240229      # Balanced performance
GOOGLE_MODEL=gemini-pro                       # Good multilingual support
```

## 🎯 **Feature Migration Guide**

### **Chat Functionality**
| v1.0 Feature | v2.0 Enhancement | Migration Notes |
|--------------|-------------------|-----------------|
| Basic chat | Enhanced chat with streaming | Update endpoints, add streaming support |
| Simple RAG | Advanced retrieval (MMR, compression) | Configure new retrieval modes |
| Single model | Multi-provider support | Choose optimal providers |

### **Document Processing**
| v1.0 Feature | v2.0 Enhancement | Migration Notes |
|--------------|-------------------|-----------------|
| Basic chunking | Multiple strategies | Choose chunking strategy |
| Limited formats | Extended format support | Update file processors |
| Simple metadata | Rich metadata support | Enhance metadata structure |

### **Authentication**
| v1.0 Feature | v2.0 Enhancement | Migration Notes |
|--------------|-------------------|-----------------|
| Basic JWT | Enhanced security | Update token handling |
| Simple roles | Role-based permissions | Review user permissions |
| Limited audit | Comprehensive logging | Enable audit logging |

## 🎉 **Migration Complete!**

After successful migration, you'll have access to:

- **Multiple AI providers** for optimal performance and cost
- **Advanced retrieval strategies** for better RAG quality
- **Pluggable architecture** for easy provider switching
- **Enhanced monitoring** and logging capabilities
- **Multi-tenant support** for SaaS applications
- **LangChain integration** for composable AI pipelines

## 📞 **Getting Help**

If you encounter issues during migration:

1. **Check the logs** in `logs/` directory for detailed error messages
2. **Review configuration** using `/health/detailed` endpoint
3. **Consult documentation** in `ENHANCED_ARCHITECTURE_GUIDE.md`
4. **Use the health check** endpoint to validate system status
5. **Test incrementally** - migrate one component at a time

## 🔄 **Rollback Plan**

If you need to rollback to v1.0:

1. **Restore backup**: `cp -r /path/to/rag-llm-template-v1-backup ./`
2. **Restore database**: `psql ragllm < ragllm_backup.sql`
3. **Restore vector store**: `cp -r ./data/chroma_db_backup ./data/chroma_db`
4. **Restart services**: `docker compose restart`

Remember to always test the migration in a development environment first!
