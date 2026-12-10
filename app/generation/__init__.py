from .llm_factory import (
    BaseLLMService,
    AzureOpenAIService,
    OpenAIService,
    AnthropicService,
    GoogleService,
    OllamaService,
    LocalLLMService,
    LangChainLLMFactory,
    LLMFactory  # Backward compatibility alias
)
from .chat_service import (
    EnhancedChatService,
    ChatService  # Backward compatibility alias
)

__all__ = [
    # LLM Services
    "BaseLLMService",
    "AzureOpenAIService",
    "OpenAIService", 
    "AnthropicService",
    "GoogleService",
    "OllamaService",
    "LocalLLMService",
    "LangChainLLMFactory",
    "LLMFactory",
    
    # Chat Services
    "EnhancedChatService",
    "ChatService"
]

# Factory convenience functions
def create_llm_service(provider: str, config):
    """Convenience function to create LLM service"""
    factory = LangChainLLMFactory(config)
    return factory.create_llm(provider)

def create_chat_service(llm_service, document_retriever, **kwargs):
    """Convenience function to create chat service"""
    return EnhancedChatService(llm_service, document_retriever, **kwargs)
