from .embedding_factory import (
    BaseEmbeddingService,
    LocalEmbeddingService,
    OpenAIEmbeddingService,
    AzureOpenAIEmbeddingService,
    GoogleEmbeddingService,
    OllamaEmbeddingService,
    CohereEmbeddingService,
    AnthropicEmbeddingService,
    EmbeddingFactory
)

__all__ = [
    "BaseEmbeddingService",
    "LocalEmbeddingService", 
    "OpenAIEmbeddingService",
    "AzureOpenAIEmbeddingService",
    "GoogleEmbeddingService",
    "OllamaEmbeddingService",
    "CohereEmbeddingService",
    "AnthropicEmbeddingService",
    "EmbeddingFactory"
]

# Factory convenience function
def create_embedding_service(provider: str, config):
    """Convenience function to create embedding service"""
    factory = EmbeddingFactory(config)
    return factory.create_embedding_service(provider)
