# RAG LLM Template v2.0

## 📁 Project Structure Update

**IMPORTANT**: The main application entry point has been **moved** from the root directory to `app/main.py` for better organization.

### 🚀 How to Run the Application

#### Option 1: Using the Run Script (Recommended)
```bash
python run.py
```

#### Option 2: Direct Uvicorn Command
```bash
# Development
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Production
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

#### Option 3: Docker (if available)
```bash
docker-compose up --build
```

---

## 🔧 **BREAKING CHANGES** - v2.0

### 1. **Application Entry Point**
- **OLD**: `python main.py` 
- **NEW**: `python run.py` or `uvicorn app.main:app`

### 2. **Project Structure**
```
rag-llm-template/
├── run.py                 # 🆕 New application runner
├── main.py               # 📝 Now contains documentation only
├── app/
│   ├── main.py           # 🆕 Main application (moved from root)
│   ├── dependencies.py   # ✅ Fixed dependency injection
│   └── ...
├── config.py
├── requirements.txt
└── ...
```

### 3. **Configuration Changes**
- All configuration remains the same
- Environment variables work unchanged
- Provider switching still supported

---

## 🛠️ **Recent Fixes**

### ✅ **Critical Issues Resolved**
1. **Duplicate Main Files**: Resolved conflicting main.py files
2. **Database Models**: Confirmed all models exist and are properly structured
3. **Dependency Injection**: Fixed initialization and error handling
4. **Import Paths**: Corrected all import references

### ✅ **Enhanced Features**
1. **Better Error Handling**: Comprehensive exception handling in dependencies
2. **Improved Logging**: Enhanced logging throughout initialization process
3. **Health Checks**: More robust health check system
4. **Configuration Validation**: Enhanced validation with better error messages

---

## 📊 **Architecture Overview**

This is a **production-ready** multi-provider RAG (Retrieval-Augmented Generation) application with:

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

---

## ⚙️ **Configuration**

Create a `.env` file based on `.env.example`:

```bash
# Application Settings
APP_NAME=RAG-LLM-Template
DEBUG=true
HOST=0.0.0.0
PORT=8000

# Database (choose one)
DATABASE_TYPE=sqlite  # postgresql, mysql, sqlite, mongodb
DATABASE_URL=sqlite:///./data/db/app.db

# Vector Store (choose one)
VECTOR_STORE_TYPE=chromadb  # chromadb, pinecone, weaviate, qdrant

# LLM Provider (choose one)
LLM_PROVIDER=openai  # azure_openai, openai, anthropic, google, ollama
OPENAI_API_KEY=your-openai-api-key

# Embedding Provider (choose one) 
EMBEDDING_PROVIDER=local  # local, openai, azure_openai, google, ollama, cohere

# Authentication
SECRET_KEY=your-super-secret-key-here

# Optional: Provider-specific settings
AZURE_OPENAI_API_KEY=your-azure-key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
PINECONE_API_KEY=your-pinecone-key
PINECONE_ENVIRONMENT=your-pinecone-env
```

---

## 🚀 **Quick Start**

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set Up Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Run Application**
   ```bash
   python run.py
   ```

4. **Access the Application**
   - API Docs: http://localhost:8000/docs
   - Health Check: http://localhost:8000/health
   - Root Endpoint: http://localhost:8000/

---

## 📚 **API Endpoints**

### 🏥 **Health & System**
- `GET /` - Root endpoint with system info
- `GET /health` - Basic health check
- `GET /health/detailed` - Detailed system health
- `GET /metrics` - Application metrics

### 🔐 **Authentication**
- `POST /auth/login` - User login
- `POST /auth/register` - User registration
- `GET /auth/me` - Current user info

### 💬 **Chat & RAG**
- `POST /chat/ask` - Ask question with RAG
- `POST /chat/stream` - Streaming chat
- `GET /chat/conversations` - Get conversations
- `GET /chat/providers` - Available providers

### 📄 **Document Management**
- `POST /documents/upload` - Upload documents
- `GET /documents` - List documents
- `DELETE /documents/{id}` - Delete document

---

## 🔄 **Migration from v1.0**

If upgrading from v1.0:

1. **Update Run Commands**
   ```bash
   # Old way
   python main.py
   
   # New way
   python run.py
   ```

2. **Update Docker/Deployment Scripts**
   ```bash
   # Update any scripts that reference "main:app" to "app.main:app"
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

3. **No Configuration Changes Required**
   - All environment variables remain the same
   - Provider configurations unchanged

---

## 🛠️ **Development**

### **Project Structure**
```
rag-llm-template/
├── run.py                          # Application runner
├── config.py                       # Configuration management
├── requirements.txt                # Dependencies
├── app/
│   ├── main.py                    # FastAPI application
│   ├── dependencies.py            # Dependency injection
│   ├── exceptions.py              # Custom exceptions
│   ├── logger.py                  # Logging configuration
│   ├── schema.py                  # Pydantic models
│   ├── auth/                      # Authentication
│   ├── db/                        # Database models & adapters
│   ├── embeddings/                # Embedding providers
│   ├── generation/                # LLM providers & chat service
│   ├── ingestion/                 # Document processing
│   ├── middleware/                # Custom middleware
│   ├── retrieval/                 # Vector stores & retrieval
│   ├── utils/                     # Utility functions
│   └── views/                     # API endpoints
├── data/                          # Data storage
├── logs/                          # Log files (auto-created)
└── tests/                         # Test files
```

### **Adding New Providers**

#### **LLM Provider**
```python
# In app/generation/llm_factory.py
class CustomLLMService(BaseLLMService):
    def _initialize_llm(self):
        # Your implementation
        pass

# Register in factory
factory.register_service(LLMProvider.CUSTOM, CustomLLMService)
```

#### **Embedding Provider**
```python  
# In app/embeddings/embedding_factory.py
class CustomEmbeddingService(BaseEmbeddingService):
    async def embed_text(self, text: str) -> List[float]:
        # Your implementation
        pass

# Register in factory
factory.register_service(EmbeddingProvider.CUSTOM, CustomEmbeddingService)
```

---

## 🔍 **Troubleshooting**

### **Common Issues**

#### **1. "ModuleNotFoundError: No module named 'app'"**
**Solution**: Use the new run method:
```bash
python run.py
```

#### **2. "Configuration errors found"**
**Solution**: Check your `.env` file and ensure all required keys are set:
```bash
# Check which provider you're using and ensure its keys are set
LLM_PROVIDER=openai
OPENAI_API_KEY=your-key-here
```

#### **3. "Database connection failed"**
**Solution**: Verify database configuration:
```bash
# For SQLite (default)
DATABASE_TYPE=sqlite
DATABASE_URL=sqlite:///./data/db/app.db

# Ensure data/db/ directory exists
mkdir -p data/db/
```

#### **4. "Vector store initialization failed"**
**Solution**: Check vector store settings:
```bash
# For ChromaDB (default)
VECTOR_STORE_TYPE=chromadb
# No additional config needed

# For Pinecone
VECTOR_STORE_TYPE=pinecone
PINECONE_API_KEY=your-key
PINECONE_ENVIRONMENT=your-env
```

---

## 📞 **Support**

- **Documentation**: Check the `/docs` endpoint when running
- **Logs**: Check the `logs/` directory for detailed error information
- **Health Check**: Visit `/health/detailed` for system diagnostics

---

## 🎯 **Next Steps**

1. **Set up your providers** (LLM, embedding, vector store)
2. **Upload some documents** via `/documents/upload`
3. **Start chatting** via `/chat/ask`
4. **Monitor health** via `/health` and `/metrics`
5. **Scale up** by switching to production providers

---

**🚀 You're all set! The RAG LLM Template v2.0 is ready for production use.**
