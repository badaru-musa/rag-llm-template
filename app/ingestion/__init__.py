from .document_processor import DocumentProcessor

__all__ = [
    "DocumentProcessor"
]

# Convenience functions
def create_document_processor(
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    embedding_service=None,
    chunking_strategy=None
):
    """Convenience function to create document processor"""
    return DocumentProcessor(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        embedding_service=embedding_service,
        chunking_strategy=chunking_strategy
    )
