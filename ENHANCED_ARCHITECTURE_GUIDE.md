# RAG LLM Template v2.0 - Enhanced Architecture Guide

## 🎯 Major Enhancements Overview

This enhanced version of the RAG LLM Template introduces significant improvements:

### ✨ **New Features**
- **🤖 Extended LLM Support**: Google Gemini, Ollama, enhanced Anthropic integration
- **🧠 Multiple Embedding Providers**: Google, Anthropic (fallback), Ollama, Cohere  
- **🗄️ Pluggable Databases**: PostgreSQL, MySQL, SQLite, MongoDB
- **📊 Multiple Vector Stores**: ChromaDB, Pinecone, Weaviate, Qdrant
- **🔗 LangChain Integration**: Advanced retrieval strategies, composable pipelines
- **🔧 Plug-and-Play Architecture**: Switch providers without code changes

## 🏗️ Enhanced Architecture

### 🔌 **Plug-and-Play Component System**

```mermaid
graph TB
    subgraph "Application Layer"
        API[FastAPI Application]
        DI[Dependency Injection Container]
    end
    
    subgraph "LLM Providers"
        Azure[Azure OpenAI]
        OpenAI[OpenAI]
        Anthropic[Anthropic Claude]
        Google[Google Gemini] 
        Ollama[Ollama Local]
    end
    
    subgraph "Embedding Providers"
        ELocal[Local/HuggingFace]
        EOpenAI[OpenAI Embeddings]
        EAzure[Azure OpenAI Embeddings]
        EGoogle[Google Embeddings]
        EOllama[Ollama Embeddings]
        ECohere[Cohere Embeddings]
    end
    
    subgraph "Vector Stores"
        Chroma[ChromaDB]
        Pinecone[Pinecone]
        Weaviate[Weaviate]
        Qdrant[Qdrant]
    end
    
    subgraph "Databases"
        Postgres[PostgreSQL]
        MySQL[MySQL]
        SQLite[SQLite]
        Mongo[MongoDB]
    end
    
    API --> DI
    DI --> Azure & OpenAI & Anthropic & Google & Ollama
    DI --> ELocal & EOpenAI & EAzure & EGoogle & EOllama & ECohere
    DI --> Chroma & Pinecone & Weaviate & Qdrant
    DI --> Postgres & MySQL & SQLite & Mongo
```

## 🔧 **Component Factories**

### 1. **LLM Factory (LangChain-Powered)**

```python
# app/generation/llm_factory.py
class LangChainLLMFactory:
    """Factory for creating LangChain-based LLM services"""
    
    def create_llm(self, provider: str) -> BaseLLMService:
        # Supports: azure_openai, openai, anthropic, google, ollama, local
        pass
```

**Features:**
- **LangChain Integration**: Uses LangChain's unified interface
- **Streaming Support**: All providers support streaming responses
- **Async Operations**: Full async/await support
- **Error Handling**: Consistent error handling across providers

### 2. **Enhanced Embedding Factory**

```python
# app/embeddings/embedding_factory.py
class EmbeddingFactory:
    """Factory supporting multiple embedding providers"""
    
    def create_embedding_service(self, provider: str) -> BaseEmbeddingService:
        # Supports: local, openai, azure_openai, google, ollama, cohere, anthropic
        pass
```

**New Providers:**
- **Google Embeddings**: Using `models/embedding-001`
- **Ollama Embeddings**: Local embedding models via Ollama
- **Cohere Embeddings**: Cohere's multilingual embeddings
- **Anthropic Fallback**: Uses local models (Claude doesn't provide embeddings)

### 3. **Vector Store Factory**

```python
# app/retrieval/vector_store_factory.py
class VectorStoreFactory:
    """Factory for creating vector stores"""
    
    def create_vector_store(self, store_type: str, settings, embedding_service) -> BaseVectorStore:
        # Supports: chromadb, pinecone, weaviate, qdrant
        pass
```

**Supported Vector Stores:**
- **ChromaDB**: Default, self-hosted, easy setup
- **Pinecone**: Managed, scalable, commercial
- **Weaviate**: Open source, GraphQL API, advanced features
- **Qdrant**: High performance, written in Rust

### 4. **Database Factory**

```python
# app/db/database_factory.py
class DatabaseFactory:
    """Factory for creating database adapters"""
    
    def create_adapter(self, settings) -> BaseDatabaseAdapter:
        # Supports: postgresql, mysql, sqlite, mongodb
        pass
```

**Database Support:**
- **PostgreSQL**: Production-ready, ACID compliant
- **MySQL**: Wide compatibility, good performance
- **SQLite**: Lightweight, file-based, development-friendly
- **MongoDB**: NoSQL, document-based, flexible schema

## 🛠️ **Configuration System**

### **Environment-Based Configuration**

```bash
# Choose your stack components
DATABASE_TYPE=postgresql          # postgresql, mysql, sqlite, mongodb
VECTOR_STORE_TYPE=chromadb       # chromadb, pinecone, weaviate, qdrant
LLM_PROVIDER=azure_openai        # azure_openai, openai, anthropic, google, ollama
EMBEDDING_PROVIDER=local         # local, openai, azure_openai, google, ollama, cohere
```

### **Provider-Specific Settings**

```bash
# Ollama Configuration (Local Models)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama2
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# Google Configuration
GOOGLE_API_KEY=your_google_api_key
GOOGLE_MODEL=gemini-pro
GOOGLE_EMBEDDING_MODEL=models/embedding-001

# Pinecone Configuration
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_ENVIRONMENT=your_environment
PINECONE_INDEX_NAME=rag-documents
```

## 🚀 **LangChain Integration**

### **Enhanced Retrieval Strategies**

```python
# app/retrieval/langchain_retriever.py
class EnhancedDocumentRetriever(BaseRetriever):
    """Enhanced retriever with multiple strategies"""
    
    def __init__(self, retrieval_mode: RetrievalMode):
        # Supports: similarity, mmr, similarity_score_threshold, top_k
        pass
```

**Retrieval Modes:**
- **Similarity**: Basic cosine similarity search
- **MMR**: Maximal Marginal Relevance for diversity
- **Score Threshold**: Filter by minimum similarity score
- **Top-K**: Simple top-k retrieval

### **Composable Retrieval Pipeline**

```python
# Create base retriever
base_retriever = DocumentRetrieverFactory.create_retriever(
    vector_store=vector_store,
    settings=settings,
    retrieval_mode=RetrievalMode.MMR
)

# Add contextual compression
compressed_retriever = DocumentRetrieverFactory.create_contextual_compression_retriever(
    base_retriever=base_retriever,
    llm=llm_service
)

# Add multi-query expansion
multi_query_retriever = DocumentRetrieverFactory.create_multi_query_retriever(
    base_retriever=compressed_retriever,
    llm=llm_service
)
```

## 📊 **Usage Examples**

### **Example 1: Full Google Stack**

```bash
# .env configuration
LLM_PROVIDER=google
GOOGLE_API_KEY=your_google_api_key
GOOGLE_MODEL=gemini-pro

EMBEDDING_PROVIDER=google
GOOGLE_EMBEDDING_MODEL=models/embedding-001

VECTOR_STORE_TYPE=weaviate
WEAVIATE_URL=http://localhost:8080

DATABASE_TYPE=postgresql
```

### **Example 2: Local Ollama Setup**

```bash
# .env configuration
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama2

EMBEDDING_PROVIDER=ollama
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

VECTOR_STORE_TYPE=chromadb
DATABASE_TYPE=sqlite
```

### **Example 3: Enterprise Pinecone Setup**

```bash
# .env configuration
LLM_PROVIDER=azure_openai
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_ENDPOINT=your_endpoint

EMBEDDING_PROVIDER=openai
OPENAI_API_KEY=your_key

VECTOR_STORE_TYPE=pinecone
PINECONE_API_KEY=your_key
PINECONE_ENVIRONMENT=your_env

DATABASE_TYPE=postgresql
```

## 🎯 **Creating Custom Applications**

### **1. Customer Support QA Bot with Multiple Models**

```python
# Custom configuration for support bot
class SupportBotConfig:
    def __init__(self):
        # Use reliable, fast models for support
        self.llm_provider = "azure_openai"
        self.embedding_provider = "openai"  # High quality embeddings
        self.vector_store_type = "pinecone"  # Managed, scalable
        self.retrieval_mode = RetrievalMode.SIMILARITY_SCORE_THRESHOLD
        self.similarity_threshold = 0.8  # High precision for support
        
# Custom retriever with support-specific logic
class SupportDocumentRetriever(EnhancedDocumentRetriever):
    async def aget_relevant_documents(self, query: str, **kwargs):
        # Add support-specific filtering
        documents = await super().aget_relevant_documents(query, **kwargs)
        
        # Filter by support categories
        filtered_docs = []
        for doc in documents:
            if doc.metadata.get("category") in ["faq", "policy", "troubleshooting"]:
                filtered_docs.append(doc)
        
        return filtered_docs
```

### **2. Legal Document Assistant with Specialized Models**

```python
# Legal-specific configuration
class LegalAssistantConfig:
    def __init__(self):
        # Use models good at reasoning and long context
        self.llm_provider = "anthropic"  # Good for legal reasoning
        self.embedding_provider = "cohere"  # Good for legal text
        self.vector_store_type = "weaviate"  # GraphQL for complex queries
        self.chunk_size = 2000  # Larger chunks for legal context
        self.retrieval_mode = RetrievalMode.MMR  # Diverse legal precedents

# Custom legal document processor
class LegalDocumentProcessor(DocumentProcessor):
    async def _create_chunks(self, content: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        # Legal-specific chunking by sections, articles, clauses
        chunks = []
        sections = self._extract_legal_sections(content)
        
        for section in sections:
            chunk = {
                "id": str(uuid.uuid4()),
                "content": section["content"],
                "metadata": {
                    **metadata,
                    "section_type": section["type"],
                    "jurisdiction": section.get("jurisdiction"),
                    "effective_date": section.get("date")
                }
            }
            chunks.append(chunk)
        
        return chunks
```

### **3. Multi-Language Academic Research Assistant**

```python
# Multi-language configuration
class AcademicResearchConfig:
    def __init__(self):
        # Use models with good multilingual support
        self.llm_provider = "google"  # Good multilingual support
        self.embedding_provider = "cohere"  # Multilingual embeddings
        self.vector_store_type = "qdrant"  # High performance for large datasets
        self.retrieval_mode = RetrievalMode.MMR  # Diverse academic sources

# Custom academic retriever
class AcademicRetriever(EnhancedDocumentRetriever):
    async def aget_relevant_documents(self, query: str, **kwargs):
        # Detect query language
        query_language = self._detect_language(query)
        
        # Get documents in multiple languages
        base_docs = await super().aget_relevant_documents(query, **kwargs)
        
        # Boost documents in the same language
        for doc in base_docs:
            doc_language = doc.metadata.get("language", "unknown")
            if doc_language == query_language:
                doc.metadata["boosted"] = True
        
        # Sort by relevance with language boost
        return sorted(base_docs, key=lambda x: (
            x.metadata.get("boosted", False),
            x.metadata.get("score", 0)
        ), reverse=True)
```

## 🔄 **Runtime Provider Switching**

### **Dynamic Configuration Changes**

```python
# Switch providers at runtime (advanced use case)
from app.dependencies import switch_llm_provider, switch_embedding_provider

# Switch to a different LLM provider
new_llm_service = await switch_llm_provider("anthropic")

# Switch to a different embedding provider  
new_embedding_service = await switch_embedding_provider("cohere")

# Note: This requires careful state management in production
```

### **A/B Testing Different Providers**

```python
class ABTestingChatService(ChatService):
    async def process_chat_request(self, request: ChatRequest, user_id: int):
        # Randomly assign users to different providers
        import random
        
        if random.random() < 0.5:
            # Use primary provider
            return await super().process_chat_request(request, user_id)
        else:
            # Use alternative provider
            alt_llm = await switch_llm_provider("anthropic")
            original_llm = self.llm_service
            self.llm_service = alt_llm
            
            try:
                response = await super().process_chat_request(request, user_id)
                # Log metrics for comparison
                self._log_ab_test_metrics(user_id, "anthropic", response)
                return response
            finally:
                self.llm_service = original_llm
```

## 🛡️ **Advanced Features**

### **1. Fallback Providers**

```python
class FallbackLLMService(BaseLLMService):
    def __init__(self, primary_provider: str, fallback_provider: str):
        self.primary = LLMFactory.create_llm(primary_provider)
        self.fallback = LLMFactory.create_llm(fallback_provider)
    
    async def generate_response(self, messages, **kwargs):
        try:
            return await self.primary.generate_response(messages, **kwargs)
        except Exception as e:
            logger.warning(f"Primary LLM failed: {e}, using fallback")
            return await self.fallback.generate_response(messages, **kwargs)
```

### **2. Ensemble Retrievers**

```python
from langchain.retrievers import EnsembleRetriever

# Combine multiple retrieval strategies
ensemble_retriever = EnsembleRetriever(
    retrievers=[similarity_retriever, mmr_retriever, keyword_retriever],
    weights=[0.5, 0.3, 0.2]
)
```

### **3. Custom Vector Store Implementation**

```python
class CustomVectorStore(BaseVectorStore):
    """Custom vector store implementation"""
    
    def __init__(self, settings: Settings, embedding_service: BaseEmbeddingService):
        super().__init__(settings, embedding_service)
        # Custom initialization
    
    async def search(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        # Custom search logic
        pass

# Register the custom store
VectorStoreFactory.register_store(VectorStoreType.CUSTOM, CustomVectorStore)
```

## 📈 **Performance Optimizations**

### **1. Embedding Caching**

```python
class CachedEmbeddingService(BaseEmbeddingService):
    def __init__(self, base_service: BaseEmbeddingService):
        self.base_service = base_service
        self.cache = {}
    
    async def embed_text(self, text: str) -> List[float]:
        if text in self.cache:
            return self.cache[text]
        
        embedding = await self.base_service.embed_text(text)
        self.cache[text] = embedding
        return embedding
```

### **2. Batch Processing**

```python
class BatchEmbeddingService(BaseEmbeddingService):
    async def embed_texts_batch(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = await self.embed_texts(batch)
            all_embeddings.extend(batch_embeddings)
        return all_embeddings
```

## 🔍 **Monitoring & Observability**

### **Health Check System**

```python
# Check all components
system_health = await container.health_check()

# Returns:
{
    "database": True,
    "vector_store": True,
    "embedding_service": True,
    "overall": True,
    "configuration_errors": []
}
```

### **System Information**

```python
# Get comprehensive system info
system_info = await get_system_info()

# Returns provider availability, health status, and configuration
```

## 🚀 **Deployment Scenarios**

### **1. Local Development**

```bash
# Simple local setup
LLM_PROVIDER=ollama
EMBEDDING_PROVIDER=local
VECTOR_STORE_TYPE=chromadb  
DATABASE_TYPE=sqlite

docker compose up --build
```

### **2. Production Deployment**

```bash
# Managed services for production
LLM_PROVIDER=azure_openai
EMBEDDING_PROVIDER=openai
VECTOR_STORE_TYPE=pinecone
DATABASE_TYPE=postgresql  # Managed PostgreSQL

# External database URL
DATABASE_URL=postgresql://user:pass@prod-db:5432/ragllm
```

### **3. Hybrid Deployment**

```bash
# Mix of local and cloud services
LLM_PROVIDER=ollama           # Local LLM for privacy
EMBEDDING_PROVIDER=openai     # Cloud embeddings for quality
VECTOR_STORE_TYPE=weaviate    # Self-hosted but scalable
DATABASE_TYPE=postgresql
```

This enhanced architecture provides unprecedented flexibility while maintaining simplicity for basic use cases. The plug-and-play design allows you to optimize for cost, performance, privacy, or specific requirements without changing your application code.
