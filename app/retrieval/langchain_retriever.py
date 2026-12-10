from typing import List, Dict, Any, Optional
from langchain_core.retrievers import BaseRetriever
from langchain_core.documents import Document
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain.retrievers import (
    ContextualCompressionRetriever,
    EnsembleRetriever,
    MultiQueryRetriever,
    ParentDocumentRetriever
)
from langchain.retrievers.document_compressors import (
    DocumentCompressorPipeline,
    EmbeddingsFilter,
    LLMChainExtractor,
    LLMChainFilter
)
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import VectorStore
from langchain_core.runnables import RunnableConfig
from app.retrieval.vector_store_factory import BaseVectorStore
from app.schema import DocumentChunk
from app.enums import RetrievalMode
from app.exceptions import VectorStoreError
from app.logger import logger
from config import Settings


class LangChainVectorStoreWrapper:
    """Wrapper to adapt our BaseVectorStore to LangChain's VectorStore interface"""
    
    def __init__(self, vector_store: BaseVectorStore):
        self.vector_store = vector_store
        self.embedding_function = vector_store.embedding_service
    
    async def similarity_search(
        self,
        query: str,
        k: int = 4,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[Document]:
        """Search for similar documents"""
        try:
            results = await self.vector_store.search(
                query=query,
                n_results=k,
                where=filter,
                **kwargs
            )
            
            # Convert to LangChain Document format
            documents = []
            for result in results:
                doc = Document(
                    page_content=result["content"],
                    metadata={
                        **result["metadata"],
                        "id": result["id"],
                        "score": result["score"]
                    }
                )
                documents.append(doc)
            
            return documents
            
        except Exception as e:
            logger.error(f"Error in similarity search: {str(e)}")
            raise VectorStoreError(f"Failed to search documents: {str(e)}")
    
    async def similarity_search_with_score(
        self,
        query: str,
        k: int = 4,
        filter: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> List[tuple]:
        """Search for similar documents with scores"""
        try:
            results = await self.vector_store.search(
                query=query,
                n_results=k,
                where=filter,
                **kwargs
            )
            
            # Convert to LangChain format with scores
            documents_with_scores = []
            for result in results:
                doc = Document(
                    page_content=result["content"],
                    metadata={
                        **result["metadata"],
                        "id": result["id"]
                    }
                )
                documents_with_scores.append((doc, result["score"]))
            
            return documents_with_scores
            
        except Exception as e:
            logger.error(f"Error in similarity search with score: {str(e)}")
            raise VectorStoreError(f"Failed to search documents: {str(e)}")


class EnhancedDocumentRetriever(BaseRetriever):
    """Enhanced document retriever using LangChain"""
    
    def __init__(
        self,
        vector_store: BaseVectorStore,
        settings: Settings,
        retrieval_mode: RetrievalMode = RetrievalMode.SIMILARITY,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.vector_store = vector_store
        self.settings = settings
        self.retrieval_mode = retrieval_mode
        self.wrapped_store = LangChainVectorStoreWrapper(vector_store)
        
        # Initialize retrieval components
        self._setup_retrievers()
    
    def _setup_retrievers(self):
        """Setup different retrieval strategies"""
        try:
            # Base similarity retriever
            self.base_retriever = self._create_base_retriever()
            
            # Enhanced retrievers based on mode
            if self.retrieval_mode == RetrievalMode.MMR:
                self.retriever = self._create_mmr_retriever()
            elif self.retrieval_mode == RetrievalMode.SIMILARITY_SCORE_THRESHOLD:
                self.retriever = self._create_threshold_retriever()
            else:
                self.retriever = self.base_retriever
                
        except Exception as e:
            logger.warning(f"Failed to setup advanced retrievers: {str(e)}")
            self.retriever = self.base_retriever
    
    def _create_base_retriever(self):
        """Create base similarity retriever"""
        return BasicRetriever(
            vector_store=self.vector_store,
            search_kwargs={
                "k": self.settings.max_chunks_returned,
                "score_threshold": self.settings.similarity_threshold
            }
        )
    
    def _create_mmr_retriever(self):
        """Create MMR (Maximal Marginal Relevance) retriever"""
        try:
            # This would need a proper LangChain VectorStore implementation
            # For now, we'll use the base retriever with MMR-like logic
            return MMRRetriever(
                vector_store=self.vector_store,
                search_kwargs={
                    "k": self.settings.max_chunks_returned * 2,  # Fetch more for diversity
                    "fetch_k": self.settings.max_chunks_returned * 3,
                    "lambda_mult": 0.5  # Balance between relevance and diversity
                }
            )
        except Exception:
            return self.base_retriever
    
    def _create_threshold_retriever(self):
        """Create threshold-based retriever"""
        return ThresholdRetriever(
            vector_store=self.vector_store,
            score_threshold=self.settings.similarity_threshold,
            k=self.settings.max_chunks_returned
        )
    
    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:
        """Get relevant documents for a query"""
        try:
            # Use async method in sync context
            import asyncio
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(
                self.aget_relevant_documents(query, run_manager=run_manager)
            )
        except Exception as e:
            logger.error(f"Error retrieving documents: {str(e)}")
            return []
    
    async def aget_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:
        """Async get relevant documents"""
        try:
            return await self.retriever.get_relevant_documents(query)
        except Exception as e:
            logger.error(f"Error in async document retrieval: {str(e)}")
            return []


class BasicRetriever:
    """Basic similarity retriever"""
    
    def __init__(self, vector_store: BaseVectorStore, search_kwargs: Dict[str, Any]):
        self.vector_store = vector_store
        self.search_kwargs = search_kwargs
    
    async def get_relevant_documents(self, query: str) -> List[Document]:
        """Get relevant documents using basic similarity search"""
        try:
            results = await self.vector_store.search(
                query=query,
                n_results=self.search_kwargs.get("k", 5),
                score_threshold=self.search_kwargs.get("score_threshold")
            )
            
            documents = []
            for result in results:
                doc = Document(
                    page_content=result["content"],
                    metadata={
                        **result["metadata"],
                        "id": result["id"],
                        "score": result["score"]
                    }
                )
                documents.append(doc)
            
            return documents
            
        except Exception as e:
            logger.error(f"Error in basic retrieval: {str(e)}")
            return []


class MMRRetriever:
    """Maximal Marginal Relevance retriever"""
    
    def __init__(self, vector_store: BaseVectorStore, search_kwargs: Dict[str, Any]):
        self.vector_store = vector_store
        self.search_kwargs = search_kwargs
    
    async def get_relevant_documents(self, query: str) -> List[Document]:
        """Get relevant documents using MMR algorithm"""
        try:
            # Fetch more documents than needed
            k = self.search_kwargs.get("k", 10)
            fetch_k = self.search_kwargs.get("fetch_k", k * 2)
            lambda_mult = self.search_kwargs.get("lambda_mult", 0.5)
            
            # Get initial candidates
            candidates = await self.vector_store.search(
                query=query,
                n_results=fetch_k
            )
            
            if not candidates:
                return []
            
            # Apply MMR selection
            selected = self._mmr_selection(candidates, k, lambda_mult)
            
            # Convert to LangChain Documents
            documents = []
            for result in selected:
                doc = Document(
                    page_content=result["content"],
                    metadata={
                        **result["metadata"],
                        "id": result["id"],
                        "score": result["score"]
                    }
                )
                documents.append(doc)
            
            return documents
            
        except Exception as e:
            logger.error(f"Error in MMR retrieval: {str(e)}")
            return []
    
    def _mmr_selection(
        self,
        candidates: List[Dict[str, Any]],
        k: int,
        lambda_mult: float
    ) -> List[Dict[str, Any]]:
        """Apply MMR selection algorithm"""
        try:
            import numpy as np
            
            if len(candidates) <= k:
                return candidates
            
            # Extract embeddings (we'd need to store these)
            # For now, use a simplified diversity measure based on content similarity
            selected = [candidates[0]]  # Start with most relevant
            remaining = candidates[1:]
            
            while len(selected) < k and remaining:
                best_idx = 0
                best_score = -float('inf')
                
                for i, candidate in enumerate(remaining):
                    # Relevance score
                    relevance = candidate["score"]
                    
                    # Diversity score (simplified - based on content overlap)
                    max_similarity = 0
                    for selected_doc in selected:
                        similarity = self._content_similarity(
                            candidate["content"],
                            selected_doc["content"]
                        )
                        max_similarity = max(max_similarity, similarity)
                    
                    # MMR score
                    mmr_score = lambda_mult * relevance - (1 - lambda_mult) * max_similarity
                    
                    if mmr_score > best_score:
                        best_score = mmr_score
                        best_idx = i
                
                selected.append(remaining.pop(best_idx))
            
            return selected
            
        except Exception as e:
            logger.error(f"Error in MMR selection: {str(e)}")
            return candidates[:k]
    
    def _content_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts (simplified)"""
        try:
            # Simple word overlap similarity
            words1 = set(text1.lower().split())
            words2 = set(text2.lower().split())
            
            if not words1 or not words2:
                return 0
            
            intersection = words1.intersection(words2)
            union = words1.union(words2)
            
            return len(intersection) / len(union) if union else 0
            
        except Exception:
            return 0


class ThresholdRetriever:
    """Threshold-based retriever"""
    
    def __init__(self, vector_store: BaseVectorStore, score_threshold: float, k: int):
        self.vector_store = vector_store
        self.score_threshold = score_threshold
        self.k = k
    
    async def get_relevant_documents(self, query: str) -> List[Document]:
        """Get relevant documents above threshold"""
        try:
            results = await self.vector_store.search(
                query=query,
                n_results=self.k * 2,  # Fetch more to filter
                score_threshold=self.score_threshold
            )
            
            # Filter by threshold and limit results
            filtered_results = []
            for result in results:
                if result["score"] >= self.score_threshold:
                    filtered_results.append(result)
                if len(filtered_results) >= self.k:
                    break
            
            # Convert to LangChain Documents
            documents = []
            for result in filtered_results:
                doc = Document(
                    page_content=result["content"],
                    metadata={
                        **result["metadata"],
                        "id": result["id"],
                        "score": result["score"]
                    }
                )
                documents.append(doc)
            
            return documents
            
        except Exception as e:
            logger.error(f"Error in threshold retrieval: {str(e)}")
            return []


class DocumentRetrieverFactory:
    """Factory for creating document retrievers"""
    
    @staticmethod
    def create_retriever(
        vector_store: BaseVectorStore,
        settings: Settings,
        retrieval_mode: RetrievalMode = RetrievalMode.SIMILARITY,
        **kwargs
    ) -> EnhancedDocumentRetriever:
        """Create a document retriever"""
        return EnhancedDocumentRetriever(
            vector_store=vector_store,
            settings=settings,
            retrieval_mode=retrieval_mode,
            **kwargs
        )
    
    @staticmethod
    def create_contextual_compression_retriever(
        base_retriever: EnhancedDocumentRetriever,
        llm,
        **kwargs
    ):
        """Create a contextual compression retriever"""
        try:
            from langchain.retrievers.document_compressors import LLMChainExtractor
            
            compressor = LLMChainExtractor.from_llm(llm)
            return ContextualCompressionRetriever(
                base_compressor=compressor,
                base_retriever=base_retriever
            )
        except Exception as e:
            logger.warning(f"Failed to create compression retriever: {str(e)}")
            return base_retriever
    
    @staticmethod
    def create_multi_query_retriever(
        base_retriever: EnhancedDocumentRetriever,
        llm,
        **kwargs
    ):
        """Create a multi-query retriever"""
        try:
            return MultiQueryRetriever.from_llm(
                retriever=base_retriever,
                llm=llm,
                **kwargs
            )
        except Exception as e:
            logger.warning(f"Failed to create multi-query retriever: {str(e)}")
            return base_retriever


# Legacy compatibility
class DocumentRetriever:
    """Legacy document retriever for backward compatibility"""
    
    def __init__(
        self,
        vector_store: BaseVectorStore,
        max_chunks: int = 5,
        similarity_threshold: float = 0.7
    ):
        self.vector_store = vector_store
        self.max_chunks = max_chunks
        self.similarity_threshold = similarity_threshold
    
    async def retrieve_relevant_chunks(
        self,
        query: str,
        user_id: Optional[int] = None,
        document_ids: Optional[List[str]] = None,
        max_chunks: Optional[int] = None,
        similarity_threshold: Optional[float] = None
    ) -> List[DocumentChunk]:
        """Retrieve relevant document chunks for a query"""
        
        try:
            max_chunks = max_chunks or self.max_chunks
            similarity_threshold = similarity_threshold or self.similarity_threshold
            
            # Build where clause for filtering
            where_clause = {}
            if user_id:
                where_clause["user_id"] = user_id
            if document_ids:
                where_clause["document_id"] = {"$in": document_ids}
            
            # Search for relevant chunks
            results = await self.vector_store.search(
                query=query,
                n_results=max_chunks,
                where=where_clause if where_clause else None,
                score_threshold=similarity_threshold
            )
            
            # Convert to DocumentChunk objects
            chunks = []
            for result in results:
                chunk = DocumentChunk(
                    id=result["id"],
                    content=result["content"],
                    metadata=result["metadata"],
                    score=result["score"]
                )
                chunks.append(chunk)
            
            logger.info(f"Retrieved {len(chunks)} relevant chunks for query")
            return chunks
            
        except Exception as e:
            logger.error(f"Error retrieving relevant chunks: {str(e)}")
            raise VectorStoreError(f"Failed to retrieve relevant chunks: {str(e)}")
    
    def format_chunks_for_context(self, chunks: List[DocumentChunk]) -> str:
        """Format retrieved chunks into context string for LLM"""
        
        if not chunks:
            return ""
        
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            # Include source information
            source_info = ""
            if chunk.metadata.get("document_title"):
                source_info = f" (Source: {chunk.metadata['document_title']}, Score: {chunk.score:.3f})"
            
            context_parts.append(f"[Document {i}]{source_info}:\n{chunk.content}")
        
        return "\n\n".join(context_parts)
