"""
Legacy Document Retriever for Backward Compatibility
Provides v1.0 compatible interface for document retrieval
"""

from typing import List, Dict, Any, Optional
import asyncio
from datetime import datetime

from app.retrieval.vector_store_factory import BaseVectorStore
from app.embeddings.embedding_factory import BaseEmbeddingService
from app.schema import DocumentChunk
from app.exceptions import RetrievalError
from app.logger import logger


class DocumentRetriever:
    """Legacy document retriever for backward compatibility"""
    
    def __init__(
        self,
        vector_store: BaseVectorStore,
        embedding_service: Optional[BaseEmbeddingService] = None,
        max_chunks: int = 5,
        similarity_threshold: float = 0.7
    ):
        self.vector_store = vector_store
        self.embedding_service = embedding_service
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
        """
        Retrieve relevant document chunks for a query (legacy interface)
        
        Args:
            query: Search query
            user_id: User ID for filtering (optional)
            document_ids: List of document IDs to search within (optional)
            max_chunks: Maximum number of chunks to return
            similarity_threshold: Minimum similarity threshold
            
        Returns:
            List of DocumentChunk objects
        """
        
        try:
            # Use provided values or defaults
            max_chunks = max_chunks or self.max_chunks
            similarity_threshold = similarity_threshold or self.similarity_threshold
            
            logger.info(f"Retrieving relevant chunks for query: {query[:100]}...")
            
            # Build where clause for filtering
            where_clause = {}
            if user_id:
                where_clause["user_id"] = user_id
            if document_ids:
                where_clause["document_id"] = {"$in": document_ids}
            
            # Search for relevant chunks using base class method
            search_results = await self.vector_store.search(
                query=query,
                n_results=max_chunks * 2,  # Get more results to filter by threshold
                where=where_clause if where_clause else None,
                score_threshold=None  # We'll filter manually
            )
            
            # Convert to DocumentChunk objects and filter by similarity
            chunks = []
            for result in search_results:
                similarity_score = result.get("score", 0.0)
                
                # Skip if below threshold
                if similarity_score < similarity_threshold:
                    continue
                
                # Create DocumentChunk object
                chunk = DocumentChunk(
                    id=result["id"],
                    document_id=result["metadata"].get("document_id", "unknown"),
                    content=result.get("content", ""),
                    metadata=result.get("metadata", {}),
                    chunk_index=result["metadata"].get("chunk_index", 0),
                    start_position=result["metadata"].get("start_position"),
                    end_position=result["metadata"].get("end_position"),
                    score=similarity_score
                )
                
                chunks.append(chunk)
                
                # Stop if we have enough chunks
                if len(chunks) >= max_chunks:
                    break
            
            logger.info(f"Retrieved {len(chunks)} relevant chunks")
            return chunks
            
        except Exception as e:
            logger.error(f"Error retrieving relevant chunks: {str(e)}")
            raise RetrievalError(f"Failed to retrieve relevant chunks: {str(e)}", query=query)
    
    def format_chunks_for_context(self, chunks: List[DocumentChunk]) -> str:
        """
        Format retrieved chunks into context string for LLM (legacy interface)
        
        Args:
            chunks: List of DocumentChunk objects
            
        Returns:
            Formatted context string
        """
        
        if not chunks:
            return ""
        
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            # Include source information
            source_info = ""
            document_title = chunk.metadata.get("document_title") or chunk.metadata.get("title")
            if document_title:
                source_info = f" (Source: {document_title}"
                if chunk.score is not None:
                    source_info += f", Relevance: {chunk.score:.3f}"
                source_info += ")"
            
            context_parts.append(f"[Context {i}]{source_info}:\n{chunk.content}")
        
        return "\n\n".join(context_parts)
    
    async def get_similar_chunks(
        self,
        chunk_id: str,
        n_results: int = 5,
        similarity_threshold: float = 0.8
    ) -> List[DocumentChunk]:
        """
        Get chunks similar to a given chunk (legacy interface)
        
        Args:
            chunk_id: ID of the reference chunk
            n_results: Number of similar chunks to return
            similarity_threshold: Minimum similarity threshold
            
        Returns:
            List of similar DocumentChunk objects
        """
        
        try:
            # First get the chunk content
            # Since we don't have a direct get_document method in base class,
            # we'll search for the specific chunk
            specific_search = await self.vector_store.search(
                query="",  # Empty query
                n_results=1,
                where={"id": chunk_id}
            )
            
            if not specific_search:
                logger.warning(f"Reference chunk not found: {chunk_id}")
                return []
            
            reference_content = specific_search[0].get("content", "")
            
            # Search for similar chunks
            search_results = await self.vector_store.search(
                query=reference_content,
                n_results=n_results + 1,  # +1 to account for the reference chunk itself
                score_threshold=None
            )
            
            # Convert to DocumentChunk objects and filter
            similar_chunks = []
            for result in search_results:
                # Skip the reference chunk itself
                if result["id"] == chunk_id:
                    continue
                
                similarity_score = result.get("score", 0.0)
                
                # Skip if below threshold
                if similarity_score < similarity_threshold:
                    continue
                
                chunk = DocumentChunk(
                    id=result["id"],
                    document_id=result.get("metadata", {}).get("document_id", "unknown"),
                    content=result.get("content", ""),
                    metadata=result.get("metadata", {}),
                    chunk_index=result["metadata"].get("chunk_index", 0),
                    score=similarity_score
                )
                
                similar_chunks.append(chunk)
                
                if len(similar_chunks) >= n_results:
                    break
            
            logger.info(f"Found {len(similar_chunks)} similar chunks for {chunk_id}")
            return similar_chunks
            
        except Exception as e:
            logger.error(f"Error getting similar chunks: {str(e)}")
            raise RetrievalError(f"Failed to get similar chunks: {str(e)}")
    
    async def get_document_chunks(
        self,
        document_id: str,
        limit: int = 100,
        offset: int = 0
    ) -> List[DocumentChunk]:
        """
        Get all chunks for a specific document (legacy interface)
        
        Args:
            document_id: Document ID
            limit: Maximum number of chunks to return
            offset: Number of chunks to skip
            
        Returns:
            List of DocumentChunk objects for the document
        """
        
        try:
            # Search with document filter
            # Use a simple search with where clause
            search_results = await self.vector_store.search(
                query="",  # Empty query
                n_results=10000,  # Large number to get all chunks
                where={"document_id": document_id},
                score_threshold=None
            )
            
            # Convert to DocumentChunk objects
            chunks = []
            for result in search_results[offset:offset + limit]:
                chunk = DocumentChunk(
                    id=result["id"],
                    document_id=result.get("metadata", {}).get("document_id", document_id),
                    content=result.get("content", ""),
                    metadata=result.get("metadata", {}),
                    chunk_index=result["metadata"].get("chunk_index", 0)
                )
                chunks.append(chunk)
            
            # Sort by chunk index for consistent ordering
            chunks.sort(key=lambda x: x.chunk_index)
            
            logger.info(f"Retrieved {len(chunks)} chunks for document {document_id}")
            return chunks
            
        except Exception as e:
            logger.error(f"Error getting document chunks: {str(e)}")
            raise RetrievalError(f"Failed to get document chunks: {str(e)}")
    
    async def delete_document_chunks(self, document_id: str) -> int:
        """
        Delete all chunks for a specific document (legacy interface)
        
        Args:
            document_id: Document ID
            
        Returns:
            Number of chunks deleted
        """
        
        try:
            # Get all chunks for the document
            chunks = await self.get_document_chunks(document_id, limit=10000)
            
            if not chunks:
                logger.info(f"No chunks found for document {document_id}")
                return 0
            
            # Delete chunks
            chunk_ids = [chunk.id for chunk in chunks]
            deleted_count = await self.vector_store.delete_documents(chunk_ids)
            
            logger.info(f"Deleted {deleted_count} chunks for document {document_id}")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error deleting document chunks: {str(e)}")
            raise RetrievalError(f"Failed to delete document chunks: {str(e)}")
    
    def get_retrieval_stats(self) -> Dict[str, Any]:
        """
        Get retrieval statistics (legacy interface)
        
        Returns:
            Dictionary with retrieval statistics
        """
        
        try:
            collection_info = await self.vector_store.get_collection_stats()
            
            return {
                "total_chunks": collection_info["document_count"],
                "collection_name": collection_info["collection_name"],
                "similarity_threshold": self.similarity_threshold,
                "max_chunks": self.max_chunks,
                "embedding_dimension": self.embedding_service.get_dimension() if self.embedding_service else 384,
                "last_updated": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting retrieval stats: {str(e)}")
            return {
                "error": str(e),
                "last_updated": datetime.utcnow().isoformat()
            }


# Factory function for legacy compatibility
def create_document_retriever(
    vector_store: Optional[BaseVectorStore] = None,
    embedding_service: Optional[BaseEmbeddingService] = None,
    max_chunks: int = 5,
    similarity_threshold: float = 0.7,
    collection_name: str = "documents",
    persist_directory: str = "./data/chroma_db"
) -> DocumentRetriever:
    """
    Create document retriever with legacy interface
    
    Args:
        vector_store: ChromaVectorStore instance (optional)
        embedding_service: Embedding service instance (optional) 
        max_chunks: Maximum chunks to retrieve
        similarity_threshold: Similarity threshold
        collection_name: ChromaDB collection name (if vector_store not provided)
        persist_directory: ChromaDB persist directory (if vector_store not provided)
        
    Returns:
        DocumentRetriever instance
    """
    
    # Use provided vector store or create default
    if vector_store is None:
        from app.retrieval.vector_store_factory import VectorStoreFactory
        from config import settings
        
        # Use provided embedding service or create default
        if embedding_service is None:
            from app.embeddings.embedding_factory import EmbeddingFactory
            embedding_factory = EmbeddingFactory(settings)
            embedding_service = embedding_factory.create_embedding_service("local")
        
        settings.vector_collection_name = collection_name
        settings.vector_persist_directory = persist_directory
        vector_store = VectorStoreFactory.create_vector_store(
            "chromadb", settings, embedding_service
        )
        import asyncio
        asyncio.run(vector_store.initialize())
    
    return DocumentRetriever(
        vector_store=vector_store,
        embedding_service=embedding_service,
        max_chunks=max_chunks,
        similarity_threshold=similarity_threshold
    )
