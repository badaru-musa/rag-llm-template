# Building Custom Applications with RAG LLM Template v2.0

This guide demonstrates how to leverage the enhanced RAG LLM Template to build sophisticated applications with pluggable components, multiple AI providers, and advanced retrieval strategies.

## 🎯 **Template Capabilities Overview**

### **Multi-Provider Support**
- **LLMs**: Azure OpenAI, OpenAI, Anthropic, Google Gemini, Ollama (local)
- **Embeddings**: Local, OpenAI, Azure OpenAI, Google, Ollama, Cohere, Anthropic (fallback)
- **Vector Stores**: ChromaDB, Pinecone, Weaviate, Qdrant  
- **Databases**: PostgreSQL, MySQL, SQLite, MongoDB

### **Advanced Features**
- **LangChain Integration**: Advanced retrieval strategies, composable pipelines
- **Plug-and-Play Architecture**: Change providers via environment variables
- **Enhanced Retrieval**: MMR, contextual compression, multi-query expansion
- **Flexible Configuration**: Environment-based, runtime switching support

## 🏗️ **Application Architecture Patterns**

### **Pattern 1: Multi-Modal Customer Support System**

Build a customer support system that can handle different types of queries using optimal AI providers for each use case.

#### **Setup Configuration**

```bash
# .env file for customer support
APP_NAME=Customer-Support-AI-System

# Use reliable, fast models for different scenarios
LLM_PROVIDER=azure_openai           # Primary for most queries
EMBEDDING_PROVIDER=openai           # High-quality embeddings
VECTOR_STORE_TYPE=pinecone         # Scalable managed solution
DATABASE_TYPE=postgresql           # Production database

# Advanced retrieval settings
RETRIEVAL_MODE=similarity_score_threshold
SIMILARITY_THRESHOLD=0.8           # High precision for support
CHUNK_SIZE=800                     # Smaller chunks for precise answers
MAX_CHUNKS_RETURNED=3              # Focused context
```

#### **Custom Service Implementation**

```python
# app/custom/support_service.py
from typing import Dict, List, Optional
from app.generation.llm_factory import LangChainLLMFactory
from app.embeddings.embedding_factory import EmbeddingFactory
from app.retrieval.langchain_retriever import DocumentRetrieverFactory, EnhancedDocumentRetriever
from app.enums import RetrievalMode
from config import Settings

class MultiModalSupportService:
    """Advanced customer support service with provider switching"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.llm_factory = LangChainLLMFactory(settings)
        self.embedding_factory = EmbeddingFactory(settings)
        
        # Initialize multiple LLM providers for different use cases
        self.primary_llm = self.llm_factory.create_llm("azure_openai")
        self.reasoning_llm = self.llm_factory.create_llm("anthropic")  # For complex issues
        self.local_llm = self.llm_factory.create_llm("ollama")  # For privacy-sensitive queries
        
        # Setup specialized retrievers
        self._setup_retrievers()
    
    def _setup_retrievers(self):
        """Setup different retrievers for different query types"""
        embedding_service = self.embedding_factory.create_embedding_service("openai")
        
        # FAQ retriever - high precision
        self.faq_retriever = DocumentRetrieverFactory.create_retriever(
            vector_store=self.vector_store,
            settings=self.settings,
            retrieval_mode=RetrievalMode.SIMILARITY_SCORE_THRESHOLD
        )
        
        # Policy retriever - comprehensive context
        self.policy_retriever = DocumentRetrieverFactory.create_retriever(
            vector_store=self.vector_store,
            settings=self.settings,
            retrieval_mode=RetrievalMode.MMR  # Diverse policy context
        )
        
        # Technical troubleshooting - multi-query expansion
        self.tech_retriever = DocumentRetrieverFactory.create_multi_query_retriever(
            base_retriever=self.faq_retriever,
            llm=self.primary_llm
        )
    
    async def process_support_query(
        self, 
        query: str, 
        user_id: int,
        query_type: str = "general"
    ) -> Dict:
        """Process support query with optimal provider selection"""
        
        # Classify query and select appropriate components
        if query_type == "faq":
            retriever = self.faq_retriever
            llm = self.primary_llm
        elif query_type == "policy":
            retriever = self.policy_retriever
            llm = self.reasoning_llm  # Better for policy interpretation
        elif query_type == "technical":
            retriever = self.tech_retriever
            llm = self.primary_llm
        elif query_type == "sensitive":
            retriever = self.faq_retriever
            llm = self.local_llm  # Keep sensitive data local
        else:
            # Auto-classify query type
            query_type = await self._classify_query(query)
            return await self.process_support_query(query, user_id, query_type)
        
        # Retrieve relevant context
        documents = await retriever.aget_relevant_documents(query)
        context = self._format_support_context(documents, query_type)
        
        # Generate response with appropriate model
        messages = [
            {"role": "system", "content": self._get_support_prompt(query_type)},
            {"role": "user", "content": f"Context: {context}\n\nQuestion: {query}"}
        ]
        
        response = await llm.generate_response(messages)
        
        # Add metadata for tracking
        return {
            "response": response,
            "query_type": query_type,
            "model_used": llm.__class__.__name__,
            "sources": [{"id": doc.metadata.get("id"), "score": doc.metadata.get("score")} for doc in documents],
            "confidence": self._calculate_confidence(documents)
        }
    
    async def _classify_query(self, query: str) -> str:
        """Classify query type using a small, fast model"""
        classification_prompt = f"""
        Classify this customer support query into one of these categories:
        - faq: General questions with standard answers
        - policy: Questions about policies, terms, procedures
        - technical: Technical troubleshooting or how-to questions
        - sensitive: Queries involving personal data or account issues
        
        Query: {query}
        
        Category:"""
        
        response = await self.primary_llm.generate_response([
            {"role": "user", "content": classification_prompt}
        ])
        
        return response.strip().lower()
    
    def _get_support_prompt(self, query_type: str) -> str:
        """Get specialized system prompt based on query type"""
        prompts = {
            "faq": """You are a helpful customer support assistant. Answer questions clearly and concisely based on the FAQ context provided. If you can't find the answer in the FAQ, say so and suggest contacting human support.""",
            
            "policy": """You are a policy expert assistant. Interpret policies accurately and explain them in simple terms. Always cite specific policy sections when applicable. If interpretation is unclear, recommend speaking with a human agent.""",
            
            "technical": """You are a technical support specialist. Provide step-by-step troubleshooting instructions based on the technical documentation. Be precise and include safety warnings when appropriate.""",
            
            "sensitive": """You are a secure customer support assistant. Handle personal information carefully and only provide information that's directly relevant to the query. Never expose sensitive data in responses."""
        }
        
        return prompts.get(query_type, prompts["faq"])
```

#### **Custom Endpoints for Support System**

```python
# app/views/support.py
from fastapi import APIRouter, Depends, HTTPException
from app.custom.support_service import MultiModalSupportService
from app.auth import get_current_active_user
from app.schema import UserResponse

router = APIRouter()

@router.post("/support/ask")
async def ask_support_question(
    query: str,
    category: str = "general",
    priority: str = "normal",
    current_user: UserResponse = Depends(get_current_active_user),
    support_service: MultiModalSupportService = Depends()
):
    """Enhanced support endpoint with provider optimization"""
    
    try:
        # Process with optimal provider selection
        result = await support_service.process_support_query(
            query=query,
            user_id=current_user.id,
            query_type=category
        )
        
        # Add support ticket if confidence is low
        if result["confidence"] < 0.7:
            result["escalation_recommended"] = True
            result["escalation_reason"] = "Low confidence answer"
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/support/providers")
async def get_available_providers():
    """Get information about available AI providers"""
    from app.dependencies import get_system_info
    return await get_system_info()
```

### **Pattern 2: Multi-Language Academic Research Assistant**

Build a research assistant that can work with documents in multiple languages and use different AI providers for optimal results.

#### **Configuration for Academic Use**

```bash
# .env file for academic research
APP_NAME=Academic-Research-Assistant

# Use models with strong multilingual and reasoning capabilities
LLM_PROVIDER=google                # Good multilingual support
EMBEDDING_PROVIDER=cohere          # Multilingual embeddings
VECTOR_STORE_TYPE=weaviate         # GraphQL for complex queries
DATABASE_TYPE=postgresql

# Research-optimized settings
CHUNK_SIZE=1500                    # Larger chunks for academic context
CHUNK_OVERLAP=300                  # More overlap for continuity
MAX_CHUNKS_RETURNED=8              # More context for research
RETRIEVAL_MODE=mmr                 # Diverse sources important for research
SIMILARITY_THRESHOLD=0.6           # Lower threshold for broader research
```

#### **Custom Academic Service**

```python
# app/custom/academic_service.py
from typing import Dict, List, Optional
import langdetect
from app.generation.llm_factory import LangChainLLMFactory
from app.embeddings.embedding_factory import EmbeddingFactory
from app.retrieval.langchain_retriever import DocumentRetrieverFactory
from app.enums import RetrievalMode

class AcademicResearchService:
    """Specialized service for academic research with multilingual support"""
    
    def __init__(self, settings):
        self.settings = settings
        self.llm_factory = LangChainLLMFactory(settings)
        self.embedding_factory = EmbeddingFactory(settings)
        
        # Initialize multiple providers for different tasks
        self.research_llm = self.llm_factory.create_llm("google")  # Multilingual
        self.analysis_llm = self.llm_factory.create_llm("anthropic")  # Deep reasoning
        self.summary_llm = self.llm_factory.create_llm("openai")  # Good at summarization
        
        # Multilingual embedding service
        self.embedding_service = self.embedding_factory.create_embedding_service("cohere")
        
        self._setup_specialized_retrievers()
    
    def _setup_specialized_retrievers(self):
        """Setup retrievers optimized for academic research"""
        
        # Citation-focused retriever
        self.citation_retriever = DocumentRetrieverFactory.create_retriever(
            vector_store=self.vector_store,
            settings=self.settings,
            retrieval_mode=RetrievalMode.MMR  # Diverse academic sources
        )
        
        # Concept exploration retriever
        self.concept_retriever = DocumentRetrieverFactory.create_multi_query_retriever(
            base_retriever=self.citation_retriever,
            llm=self.research_llm
        )
        
        # Literature review retriever (with compression for relevance)
        self.literature_retriever = DocumentRetrieverFactory.create_contextual_compression_retriever(
            base_retriever=self.citation_retriever,
            llm=self.analysis_llm
        )
    
    async def research_query(
        self, 
        query: str, 
        research_type: str = "general",
        language: Optional[str] = None
    ) -> Dict:
        """Process research query with language detection and optimal retrieval"""
        
        # Detect language if not specified
        if not language:
            try:
                language = langdetect.detect(query)
            except:
                language = "en"
        
        # Select appropriate retriever based on research type
        if research_type == "citation":
            retriever = self.citation_retriever
        elif research_type == "concept":
            retriever = self.concept_retriever
        elif research_type == "literature_review":
            retriever = self.literature_retriever
        else:
            retriever = self.citation_retriever
        
        # Enhance query for academic context
        enhanced_query = await self._enhance_academic_query(query, language)
        
        # Retrieve relevant documents
        documents = await retriever.aget_relevant_documents(enhanced_query)
        
        # Filter and boost documents by language and academic relevance
        processed_docs = self._process_academic_documents(documents, language)
        
        # Generate research response
        response = await self._generate_academic_response(
            query, processed_docs, research_type, language
        )
        
        return {
            "response": response,
            "language": language,
            "research_type": research_type,
            "sources": self._format_academic_citations(processed_docs),
            "related_concepts": await self._extract_related_concepts(query, documents)
        }
    
    async def _enhance_academic_query(self, query: str, language: str) -> str:
        """Enhance query with academic terminology and related concepts"""
        enhancement_prompt = f"""
        Enhance this research query by adding relevant academic terminology and related concepts.
        Keep the original meaning but make it more suitable for academic literature search.
        
        Original query ({language}): {query}
        
        Enhanced academic query:"""
        
        enhanced = await self.research_llm.generate_response([
            {"role": "user", "content": enhancement_prompt}
        ])
        
        return enhanced.strip()
    
    def _process_academic_documents(self, documents: List, target_language: str) -> List:
        """Process and rank documents for academic relevance"""
        processed = []
        
        for doc in documents:
            # Boost score for documents in target language
            doc_language = doc.metadata.get("language", "unknown")
            language_boost = 1.2 if doc_language == target_language else 1.0
            
            # Boost score for peer-reviewed content
            peer_reviewed_boost = 1.3 if doc.metadata.get("peer_reviewed", False) else 1.0
            
            # Boost score for recent publications
            publication_year = doc.metadata.get("publication_year", 2000)
            recency_boost = 1.1 if publication_year >= 2020 else 1.0
            
            # Calculate final score
            original_score = doc.metadata.get("score", 0)
            final_score = original_score * language_boost * peer_reviewed_boost * recency_boost
            
            doc.metadata["academic_score"] = final_score
            processed.append(doc)
        
        # Sort by academic score
        return sorted(processed, key=lambda x: x.metadata["academic_score"], reverse=True)
    
    async def _generate_academic_response(
        self, query: str, documents: List, research_type: str, language: str
    ) -> str:
        """Generate academic response with proper citations"""
        
        context = self._format_academic_context(documents)
        
        system_prompts = {
            "citation": f"""You are an academic research assistant. Provide a comprehensive answer with proper citations. 
                          Always cite sources in academic format and discuss methodological approaches where relevant.
                          Respond in {language} if not English.""",
            
            "concept": f"""You are a concept exploration assistant for academic research. Explain concepts thoroughly,
                         discuss different perspectives, and identify knowledge gaps. Respond in {language} if not English.""",
            
            "literature_review": f"""You are conducting a literature review. Synthesize information from multiple sources,
                                   identify trends, contradictions, and gaps in the literature. Respond in {language} if not English."""
        }
        
        messages = [
            {"role": "system", "content": system_prompts.get(research_type, system_prompts["citation"])},
            {"role": "user", "content": f"Research Context:\n{context}\n\nResearch Question: {query}"}
        ]
        
        # Use appropriate LLM based on research type
        llm = self.analysis_llm if research_type == "literature_review" else self.research_llm
        
        return await llm.generate_response(messages)
    
    def _format_academic_citations(self, documents: List) -> List[Dict]:
        """Format documents as academic citations"""
        citations = []
        
        for i, doc in enumerate(documents, 1):
            citation = {
                "number": i,
                "title": doc.metadata.get("title", "Unknown Title"),
                "authors": doc.metadata.get("authors", "Unknown Authors"),
                "journal": doc.metadata.get("journal", "Unknown Journal"),
                "year": doc.metadata.get("publication_year", "Unknown Year"),
                "doi": doc.metadata.get("doi"),
                "relevance_score": doc.metadata.get("academic_score", 0),
                "excerpt": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content
            }
            citations.append(citation)
        
        return citations
```

### **Pattern 3: Privacy-First Legal Document Assistant**

Build a legal assistant that uses local models for sensitive documents while leveraging cloud models for general legal knowledge.

#### **Hybrid Privacy Configuration**

```bash
# .env file for legal assistant
APP_NAME=Legal-Document-Assistant

# Hybrid approach: Local for sensitive, cloud for general
LLM_PROVIDER=ollama                # Local LLM for sensitive documents
EMBEDDING_PROVIDER=local           # Local embeddings for privacy
VECTOR_STORE_TYPE=chromadb         # Self-hosted vector store
DATABASE_TYPE=sqlite               # Local database

# Alternative providers for non-sensitive queries
SECONDARY_LLM_PROVIDER=anthropic   # Cloud LLM for general legal knowledge
SECONDARY_EMBEDDING_PROVIDER=openai

# Legal-specific settings
CHUNK_SIZE=2000                    # Larger chunks for legal context
SIMILARITY_THRESHOLD=0.75          # High precision for legal advice
```

#### **Privacy-Aware Legal Service**

```python
# app/custom/legal_service.py
from typing import Dict, List, Optional, Tuple
from app.generation.llm_factory import LangChainLLMFactory
from app.embeddings.embedding_factory import EmbeddingFactory
from enum import Enum

class SensitivityLevel(Enum):
    PUBLIC = "public"
    CONFIDENTIAL = "confidential"
    PRIVILEGED = "privileged"

class PrivacyAwareLegalService:
    """Legal service with privacy-first architecture"""
    
    def __init__(self, settings):
        self.settings = settings
        self.llm_factory = LangChainLLMFactory(settings)
        
        # Local models for sensitive data
        self.local_llm = self.llm_factory.create_llm("ollama")
        self.local_embeddings = EmbeddingFactory(settings).create_embedding_service("local")
        
        # Cloud models for general legal knowledge
        self.cloud_llm = self.llm_factory.create_llm("anthropic")
        self.cloud_embeddings = EmbeddingFactory(settings).create_embedding_service("openai")
        
        # Different vector stores for different sensitivity levels
        self._setup_privacy_layers()
    
    def _setup_privacy_layers(self):
        """Setup different storage layers based on sensitivity"""
        from app.retrieval.vector_store_factory import VectorStoreFactory
        
        # Local vector store for sensitive documents
        self.sensitive_vector_store = VectorStoreFactory.create_vector_store(
            "chromadb", self.settings, self.local_embeddings
        )
        
        # Could use cloud vector store for public legal knowledge
        # self.public_vector_store = VectorStoreFactory.create_vector_store(
        #     "pinecone", self.settings, self.cloud_embeddings
        # )
    
    async def legal_query(
        self, 
        query: str, 
        document_ids: Optional[List[str]] = None,
        sensitivity_level: SensitivityLevel = SensitivityLevel.CONFIDENTIAL
    ) -> Dict:
        """Process legal query with privacy considerations"""
        
        # Classify the sensitivity of the query
        query_sensitivity = await self._classify_query_sensitivity(query)
        
        # Use highest sensitivity level between query and specified level
        effective_sensitivity = max(query_sensitivity, sensitivity_level, key=lambda x: x.value)
        
        # Select appropriate models and storage based on sensitivity
        if effective_sensitivity in [SensitivityLevel.CONFIDENTIAL, SensitivityLevel.PRIVILEGED]:
            llm = self.local_llm
            embeddings = self.local_embeddings
            vector_store = self.sensitive_vector_store
            processing_location = "local"
        else:
            llm = self.cloud_llm
            embeddings = self.cloud_embeddings
            vector_store = self.sensitive_vector_store  # Still use local for now
            processing_location = "cloud"
        
        # Retrieve relevant legal documents
        search_results = await vector_store.search(
            query=query,
            n_results=self.settings.max_chunks_returned,
            where={"sensitivity": {"$lte": effective_sensitivity.value}} if document_ids is None else {"id": {"$in": document_ids}}
        )
        
        # Format legal context
        legal_context = self._format_legal_context(search_results, effective_sensitivity)
        
        # Generate legal response with appropriate disclaimers
        response = await self._generate_legal_response(
            query, legal_context, effective_sensitivity, llm
        )
        
        return {
            "response": response,
            "sensitivity_level": effective_sensitivity.value,
            "processing_location": processing_location,
            "legal_disclaimer": self._get_legal_disclaimer(),
            "sources": self._format_legal_sources(search_results),
            "confidence": self._calculate_legal_confidence(search_results)
        }
    
    async def _classify_query_sensitivity(self, query: str) -> SensitivityLevel:
        """Classify the sensitivity level of a legal query"""
        
        # Use local model for classification to avoid sending sensitive data to cloud
        classification_prompt = f"""
        Classify this legal query's sensitivity level:
        - public: General legal information, publicly available
        - confidential: Client-specific but not privileged
        - privileged: Attorney-client privileged information
        
        Query: {query}
        
        Classification (just the level):"""
        
        response = await self.local_llm.generate_response([
            {"role": "user", "content": classification_prompt}
        ])
        
        classification = response.strip().lower()
        
        if "privileged" in classification:
            return SensitivityLevel.PRIVILEGED
        elif "confidential" in classification:
            return SensitivityLevel.CONFIDENTIAL
        else:
            return SensitivityLevel.PUBLIC
    
    def _format_legal_context(self, search_results: List, sensitivity: SensitivityLevel) -> str:
        """Format legal context with appropriate sensitivity handling"""
        context_parts = []
        
        for i, result in enumerate(search_results, 1):
            # Redact sensitive information if needed
            content = result["content"]
            if sensitivity == SensitivityLevel.PRIVILEGED:
                content = self._redact_sensitive_info(content)
            
            # Add source attribution
            source_info = f"[Legal Document {i}]"
            if result["metadata"].get("document_type"):
                source_info += f" ({result['metadata']['document_type']})"
            
            context_parts.append(f"{source_info}:\n{content}")
        
        return "\n\n".join(context_parts)
    
    async def _generate_legal_response(
        self, query: str, context: str, sensitivity: SensitivityLevel, llm
    ) -> str:
        """Generate legal response with appropriate disclaimers"""
        
        system_prompt = f"""
        You are a legal research assistant. Provide accurate legal information based on the provided context.
        
        IMPORTANT DISCLAIMERS:
        - This is for informational purposes only
        - Not a substitute for professional legal advice
        - Laws vary by jurisdiction
        - Sensitivity level: {sensitivity.value}
        
        Always cite specific legal authorities when possible and include relevant disclaimers.
        """
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Legal Context:\n{context}\n\nLegal Question: {query}"}
        ]
        
        return await llm.generate_response(messages)
    
    def _redact_sensitive_info(self, content: str) -> str:
        """Redact potentially sensitive information"""
        import re
        
        # Redact what might be client names, case numbers, etc.
        # This is a simplified example - real implementation would be more sophisticated
        content = re.sub(r'\b[A-Z][a-z]+ v\. [A-Z][a-z]+\b', '[CASE NAME REDACTED]', content)
        content = re.sub(r'\b\d{2}-\d{4}-\d{4}\b', '[CASE NUMBER REDACTED]', content)
        content = re.sub(r'\b[A-Z][a-z]+ [A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b', '[NAME REDACTED]', content)
        
        return content
    
    def _get_legal_disclaimer(self) -> str:
        """Get comprehensive legal disclaimer"""
        return """
        LEGAL DISCLAIMER: This response is for informational purposes only and does not constitute 
        legal advice. The information provided may not be applicable to your specific situation. 
        You should consult with a qualified attorney for advice regarding your particular circumstances. 
        Laws vary by jurisdiction and are subject to change.
        """
```

### **Pattern 4: Enterprise Multi-Tenant SaaS Platform**

Build a SaaS platform where different tenants can use different AI providers based on their preferences and requirements.

#### **Multi-Tenant Configuration**

```python
# app/custom/tenant_service.py
from typing import Dict, Optional
from dataclasses import dataclass
from app.generation.llm_factory import LangChainLLMFactory
from app.embeddings.embedding_factory import EmbeddingFactory
from app.retrieval.vector_store_factory import VectorStoreFactory

@dataclass
class TenantConfig:
    tenant_id: str
    llm_provider: str
    embedding_provider: str
    vector_store_type: str
    custom_settings: Dict
    
class MultiTenantRAGService:
    """Enterprise multi-tenant RAG service"""
    
    def __init__(self, base_settings):
        self.base_settings = base_settings
        self.tenant_configs = {}
        self.tenant_services = {}
    
    async def setup_tenant(self, tenant_config: TenantConfig):
        """Setup RAG components for a specific tenant"""
        
        # Create tenant-specific settings
        tenant_settings = self._create_tenant_settings(tenant_config)
        
        # Initialize tenant-specific services
        llm_factory = LangChainLLMFactory(tenant_settings)
        embedding_factory = EmbeddingFactory(tenant_settings)
        
        tenant_services = {
            "llm": llm_factory.create_llm(tenant_config.llm_provider),
            "embeddings": embedding_factory.create_embedding_service(tenant_config.embedding_provider),
            "vector_store": VectorStoreFactory.create_vector_store(
                tenant_config.vector_store_type, 
                tenant_settings,
                embedding_factory.create_embedding_service(tenant_config.embedding_provider)
            )
        }
        
        # Initialize vector store
        await tenant_services["vector_store"].initialize()
        
        self.tenant_services[tenant_config.tenant_id] = tenant_services
        self.tenant_configs[tenant_config.tenant_id] = tenant_config
    
    async def process_tenant_query(
        self, 
        tenant_id: str, 
        query: str, 
        user_id: int
    ) -> Dict:
        """Process query using tenant-specific configuration"""
        
        if tenant_id not in self.tenant_services:
            raise ValueError(f"Tenant {tenant_id} not configured")
        
        services = self.tenant_services[tenant_id]
        config = self.tenant_configs[tenant_id]
        
        # Retrieve documents from tenant's vector store
        search_results = await services["vector_store"].search(
            query=query,
            n_results=config.custom_settings.get("max_chunks", 5),
            where={"tenant_id": tenant_id, "user_id": user_id}  # Tenant isolation
        )
        
        # Format context
        context = self._format_tenant_context(search_results, config)
        
        # Generate response using tenant's LLM
        messages = [
            {"role": "system", "content": self._get_tenant_prompt(config)},
            {"role": "user", "content": f"Context: {context}\n\nQuery: {query}"}
        ]
        
        response = await services["llm"].generate_response(messages)
        
        return {
            "response": response,
            "tenant_id": tenant_id,
            "llm_provider": config.llm_provider,
            "embedding_provider": config.embedding_provider,
            "sources": search_results,
            "usage_tracking": {
                "tokens_used": len(response.split()),  # Simplified
                "documents_searched": len(search_results)
            }
        }
    
    def _create_tenant_settings(self, tenant_config: TenantConfig):
        """Create tenant-specific settings"""
        # Clone base settings and override with tenant-specific values
        tenant_settings = self.base_settings.copy()
        
        # Override with tenant-specific configuration
        for key, value in tenant_config.custom_settings.items():
            setattr(tenant_settings, key, value)
        
        # Set provider-specific settings
        tenant_settings.llm_provider = tenant_config.llm_provider
        tenant_settings.embedding_provider = tenant_config.embedding_provider
        tenant_settings.vector_store_type = tenant_config.vector_store_type
        
        # Tenant-specific vector collection name
        tenant_settings.vector_collection_name = f"tenant_{tenant_config.tenant_id}_docs"
        
        return tenant_settings
```

#### **Tenant Management API**

```python
# app/views/tenant_management.py
from fastapi import APIRouter, Depends, HTTPException
from app.custom.tenant_service import MultiTenantRAGService, TenantConfig
from app.auth import require_admin

router = APIRouter()

@router.post("/tenants/{tenant_id}/setup")
async def setup_tenant(
    tenant_id: str,
    llm_provider: str,
    embedding_provider: str,
    vector_store_type: str,
    custom_settings: dict = {},
    current_user = Depends(require_admin()),
    tenant_service: MultiTenantRAGService = Depends()
):
    """Setup a new tenant with specified AI providers"""
    
    tenant_config = TenantConfig(
        tenant_id=tenant_id,
        llm_provider=llm_provider,
        embedding_provider=embedding_provider,
        vector_store_type=vector_store_type,
        custom_settings=custom_settings
    )
    
    try:
        await tenant_service.setup_tenant(tenant_config)
        return {"message": f"Tenant {tenant_id} configured successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tenants/{tenant_id}/usage")
async def get_tenant_usage(
    tenant_id: str,
    current_user = Depends(require_admin())
):
    """Get usage statistics for a tenant"""
    # Implementation would track usage metrics
    pass
```

## 🚀 **Deployment and Scaling Patterns**

### **Development to Production Pipeline**

```bash
# 1. Development (Local)
LLM_PROVIDER=ollama
EMBEDDING_PROVIDER=local
VECTOR_STORE_TYPE=chromadb
DATABASE_TYPE=sqlite

# 2. Staging (Hybrid)
LLM_PROVIDER=openai
EMBEDDING_PROVIDER=openai
VECTOR_STORE_TYPE=chromadb
DATABASE_TYPE=postgresql

# 3. Production (Managed Services)
LLM_PROVIDER=azure_openai
EMBEDDING_PROVIDER=openai
VECTOR_STORE_TYPE=pinecone
DATABASE_TYPE=postgresql  # Managed PostgreSQL
```

### **Docker Compose for Different Environments**

```yaml
# docker-compose.development.yml
version: '3.8'
services:
  app:
    environment:
      - LLM_PROVIDER=ollama
      - EMBEDDING_PROVIDER=local
    depends_on:
      - ollama
      - chromadb
  
  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"

# docker-compose.production.yml  
version: '3.8'
services:
  app:
    environment:
      - LLM_PROVIDER=azure_openai
      - EMBEDDING_PROVIDER=openai
      - VECTOR_STORE_TYPE=pinecone
    # No local AI services needed
```

## 📊 **Monitoring and Analytics**

### **Custom Metrics Collection**

```python
# app/custom/metrics_service.py
class RAGMetricsService:
    """Collect and analyze RAG system metrics"""
    
    async def track_query_performance(
        self,
        tenant_id: str,
        query: str,
        response_time: float,
        model_used: str,
        chunks_retrieved: int,
        user_feedback: Optional[int] = None
    ):
        """Track query performance metrics"""
        
        metrics = {
            "timestamp": datetime.utcnow(),
            "tenant_id": tenant_id,
            "query_length": len(query),
            "response_time": response_time,
            "model_used": model_used,
            "chunks_retrieved": chunks_retrieved,
            "user_feedback": user_feedback
        }
        
        # Store metrics for analysis
        await self._store_metrics(metrics)
    
    async def analyze_model_performance(self, tenant_id: str) -> Dict:
        """Analyze performance across different models"""
        
        # Implementation would analyze metrics and provide insights
        # on which models perform best for different query types
        pass
```

This enhanced template provides the foundation for building sophisticated, production-ready RAG applications with unprecedented flexibility in AI provider selection, database choices, and deployment options. The plug-and-play architecture allows you to optimize for specific requirements while maintaining code simplicity and maintainability.
