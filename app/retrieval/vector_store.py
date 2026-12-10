"""
Legacy Vector Store Module for Backward Compatibility
This module provides v1.0 compatible ChromaVectorStore interface
"""

from typing import List, Dict, Any, Optional
from app.retrieval.vector_store_factory import ChromaVectorStore as ChromaVectorStoreBase
from app.embeddings.embedding_factory import BaseEmbeddingService
from config import settings
from app.logger import logger


class ChromaVectorStore(ChromaVectorStoreBase):
    """Legacy ChromaVectorStore wrapper for backward compatibility"""
    
    def similarity_search(
        self,
        query_embedding: List[float] = None,
        query: str = None,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        include_distances: bool = True
    ) -> List[Dict[str, Any]]:
        """Legacy synchronous similarity search method"""
        import asyncio
        
        # If query_embedding provided, need to search directly
        if query_embedding and not query:
            # Create a temporary query method that uses the embedding directly
            results = asyncio.run(self._search_by_embedding(
                query_embedding, n_results, where
            ))
        else:
            # Use the async search method
            results = asyncio.run(self.search(
                query=query or "",
                n_results=n_results,
                where=where,
                score_threshold=None
            ))
        
        # Convert to legacy format
        for result in results:
            if include_distances and "score" in result:
                result["similarity"] = result["score"]
                result["distance"] = 1 - result["score"]
            result["document"] = result.get("content", "")
        
        return results
    
    async def _search_by_embedding(
        self,
        query_embedding: List[float],
        n_results: int,
        where: Optional[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Search using a pre-computed embedding"""
        if not self.collection:
            raise ValueError("ChromaDB collection not initialized")
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"]
        )
        
        formatted_results = []
        if results["documents"] and results["documents"][0]:
            for i in range(len(results["documents"][0])):
                distance = results["distances"][0][i] if results["distances"] else 0
                similarity_score = 1 - distance
                
                formatted_results.append({
                    "id": results["ids"][0][i],
                    "content": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i] or {},
                    "score": similarity_score
                })
        
        return formatted_results
    
    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get a single document by ID (legacy method)"""
        if not self.collection:
            return None
        
        try:
            result = self.collection.get(
                ids=[document_id],
                include=["documents", "metadatas"]
            )
            
            if result["documents"] and result["documents"][0]:
                return {
                    "id": document_id,
                    "document": result["documents"][0],
                    "metadata": result["metadatas"][0] if result["metadatas"] else {}
                }
            return None
        except Exception as e:
            logger.error(f"Error getting document {document_id}: {str(e)}")
            return None
    
    def delete_documents(self, document_ids: List[str]) -> int:
        """Delete documents by IDs (legacy synchronous method)"""
        import asyncio
        return asyncio.run(super().delete_documents(document_ids))
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Get collection information (legacy method)"""
        import asyncio
        return asyncio.run(self.get_collection_stats())


def create_chroma_vector_store(
    collection_name: str = "documents",
    persist_directory: str = "./data/vector_store",
    embedding_service: Optional[BaseEmbeddingService] = None
) -> ChromaVectorStore:
    """
    Create a ChromaVectorStore with legacy interface
    
    Args:
        collection_name: Name of the ChromaDB collection
        persist_directory: Directory to persist ChromaDB data
        embedding_service: Optional embedding service instance
        
    Returns:
        ChromaVectorStore instance with legacy interface
    """
    
    # Create embedding service if not provided
    if embedding_service is None:
        from app.embeddings.embedding_factory import EmbeddingFactory
        embedding_factory = EmbeddingFactory(settings)
        embedding_service = embedding_factory.create_embedding_service("local")
    
    # Update settings for this instance
    settings.vector_collection_name = collection_name
    settings.vector_persist_directory = persist_directory
    
    # Create and initialize the vector store
    vector_store = ChromaVectorStore(settings, embedding_service)
    
    # Initialize synchronously for legacy compatibility
    import asyncio
    asyncio.run(vector_store.initialize())
    
    return vector_store
