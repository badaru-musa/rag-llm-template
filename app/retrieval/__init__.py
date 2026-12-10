from .vector_store_factory import (
    BaseVectorStore,
    ChromaVectorStore,
    PineconeVectorStore,
    WeaviateVectorStore,
    VectorStoreFactory
)
from .langchain_retriever import (
    EnhancedDocumentRetriever,
    DocumentRetrieverFactory,
    LangChainVectorStoreWrapper,
    BasicRetriever,
    MMRRetriever,
    ThresholdRetriever,
    DocumentRetriever  # Legacy compatibility
)

# Legacy imports for backward compatibility
from .vector_store import ChromaVectorStore as LegacyChromaVectorStore
from .retriever import DocumentRetriever as LegacyDocumentRetriever

__all__ = [
    # New Vector Store Components
    "BaseVectorStore",
    "ChromaVectorStore", 
    "PineconeVectorStore",
    "WeaviateVectorStore",
    "VectorStoreFactory",
    
    # New LangChain-based Retrievers
    "EnhancedDocumentRetriever",
    "DocumentRetrieverFactory", 
    "LangChainVectorStoreWrapper",
    "BasicRetriever",
    "MMRRetriever",
    "ThresholdRetriever",
    
    # Legacy Compatibility
    "DocumentRetriever",
    "LegacyChromaVectorStore",
    "LegacyDocumentRetriever",
]


# Factory convenience functions
def create_vector_store(store_type: str, settings, embedding_service):
    """Convenience function to create vector store"""
    return VectorStoreFactory.create_vector_store(store_type, settings, embedding_service)


def create_retriever(vector_store, settings, **kwargs):
    """Convenience function to create document retriever"""
    return DocumentRetrieverFactory.create_retriever(vector_store, settings, **kwargs)


def list_available_vector_stores():
    """List all available vector store types"""
    return VectorStoreFactory.list_stores()
