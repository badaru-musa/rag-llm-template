from typing import List, Dict, Any, Optional, AsyncGenerator, Tuple
from abc import ABC, abstractmethod
from langchain_core.language_models.base import BaseLanguageModel
from langchain_core.language_models.llms import LLM
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langchain_core.callbacks import CallbackManagerForLLMRun
from app.enums import LLMProvider
from app.exceptions import LLMServiceError, ConfigurationError
from config import Settings
from app.logger import logger


def _model_with(model: BaseLanguageModel, **changes: Any) -> BaseLanguageModel:
    """Return a new LangChain model with some fields changed. The old model keeps its values.

    Do not use model.copy(update=...): pydantic v1 leaves out every field
    declared with exclude=True, such as callbacks, and the copy then fails on
    its first call. construct() keeps every value, including the API client.
    """
    return type(model).construct(
        _fields_set=set(model.__fields_set__) | set(changes),
        **{**model.__dict__, **changes},
    )


class BaseLLMService(ABC):
    """Abstract base class for LLM services using LangChain"""
    
    def __init__(self, config: Settings):
        self.config = config
        self.llm: Optional[BaseLanguageModel] = None
        self._initialize_llm()
    
    @abstractmethod
    def _initialize_llm(self) -> None:
        """Initialize the LangChain LLM"""
        pass
    
    def _limit_answer(self, max_tokens: int) -> Tuple[BaseLanguageModel, Dict[str, Any]]:
        """Return the model and the call keywords that limit one answer to max_tokens.

        ChatOpenAI and AzureChatOpenAI add call keywords to the request, so the
        default passes max_tokens as a call keyword. A service whose model reads
        the limit from another place overrides this method. Never change
        self.llm here: one service object serves every request.
        """
        return self.llm, {"max_tokens": max_tokens}
    
    def _model_for_call(
        self, max_tokens: Optional[int], kwargs: Dict[str, Any]
    ) -> Tuple[BaseLanguageModel, Dict[str, Any]]:
        """Return the model and the call keywords for one request."""
        if max_tokens is None:
            return self.llm, dict(kwargs)
        llm, limit_kwargs = self._limit_answer(max_tokens)
        return llm, {**kwargs, **limit_kwargs}
    
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        **kwargs
    ) -> str:
        """Generate a response from the LLM"""
        try:
            llm, call_kwargs = self._model_for_call(max_tokens, kwargs)
            if isinstance(llm, BaseChatModel):
                # Convert messages to LangChain format
                lc_messages = self._convert_messages(messages)
                response = await llm.ainvoke(lc_messages, **call_kwargs)
                return response.content
            else:
                # For non-chat models, combine messages into a single prompt
                prompt = self._messages_to_prompt(messages)
                response = await llm.ainvoke(prompt, **call_kwargs)
                return response
        except Exception as e:
            logger.error(f"LLM generation error: {str(e)}")
            raise LLMServiceError(f"Failed to generate response: {str(e)}")
    
    async def generate_streaming_response(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """Generate a streaming response from the LLM"""
        try:
            llm, call_kwargs = self._model_for_call(max_tokens, kwargs)
            if isinstance(llm, BaseChatModel):
                lc_messages = self._convert_messages(messages)
                async for chunk in llm.astream(lc_messages, **call_kwargs):
                    if hasattr(chunk, 'content') and chunk.content:
                        yield chunk.content
            else:
                prompt = self._messages_to_prompt(messages)
                async for chunk in llm.astream(prompt, **call_kwargs):
                    if chunk:
                        yield chunk
        except Exception as e:
            logger.error(f"LLM streaming error: {str(e)}")
            raise LLMServiceError(f"Failed to generate streaming response: {str(e)}")
    
    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[BaseMessage]:
        """Convert message format to LangChain messages"""
        lc_messages = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                lc_messages.append(SystemMessage(content=content))
            elif role == "user":
                lc_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                lc_messages.append(AIMessage(content=content))
        
        return lc_messages
    
    def _messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:
        """Convert messages to a single prompt string"""
        prompt_parts = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                prompt_parts.append(f"System: {content}")
            elif role == "user":
                prompt_parts.append(f"Human: {content}")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}")
        
        return "\n".join(prompt_parts)


class AzureOpenAIService(BaseLLMService):
    """Azure OpenAI LLM service using LangChain"""
    
    def _initialize_llm(self) -> None:
        """Initialize Azure OpenAI LLM"""
        try:
            from langchain_openai import AzureChatOpenAI
            
            if not self.config.azure_openai_api_key:
                raise ConfigurationError("Azure OpenAI API key is required")
            if not self.config.azure_openai_endpoint:
                raise ConfigurationError("Azure OpenAI endpoint is required")
            
            self.llm = AzureChatOpenAI(
                azure_endpoint=self.config.azure_openai_endpoint,
                api_key=self.config.azure_openai_api_key,
                api_version=self.config.azure_openai_api_version,
                deployment_name=self.config.azure_openai_deployment_name,
                model_name=self.config.azure_openai_model_name,
                temperature=0.7,
                verbose=self.config.langchain_verbose,
            )
        except ImportError:
            raise ConfigurationError("langchain-openai library not installed")


class OpenAIService(BaseLLMService):
    """OpenAI LLM service using LangChain"""
    
    def _initialize_llm(self) -> None:
        """Initialize OpenAI LLM"""
        try:
            from langchain_openai import ChatOpenAI
            
            if not self.config.openai_api_key:
                raise ConfigurationError("OpenAI API key is required")
            
            self.llm = ChatOpenAI(
                api_key=self.config.openai_api_key,
                model=self.config.openai_model,
                temperature=0.7,
                verbose=self.config.langchain_verbose,
            )
        except ImportError:
            raise ConfigurationError("langchain-openai library not installed")


class AnthropicService(BaseLLMService):
    """Anthropic Claude LLM service using LangChain"""
    
    def _initialize_llm(self) -> None:
        """Initialize Anthropic LLM"""
        try:
            # langchain-anthropic 0.0.2 exports only ChatAnthropicMessages. It
            # takes model_name= and anthropic_api_key=. It ignores an unknown
            # keyword such as api_key= without an error.
            from langchain_anthropic import ChatAnthropicMessages
            
            if not self.config.anthropic_api_key:
                raise ConfigurationError("Anthropic API key is required")
            
            self.llm = ChatAnthropicMessages(
                anthropic_api_key=self.config.anthropic_api_key,
                model_name=self.config.anthropic_model,
                temperature=0.7,
                verbose=self.config.langchain_verbose,
            )
        except ImportError:
            raise ConfigurationError("langchain-anthropic library not installed")
    
    def _limit_answer(self, max_tokens: int) -> Tuple[BaseLanguageModel, Dict[str, Any]]:
        # ChatAnthropicMessages 0.0.2 ignores call keywords and sends its
        # max_tokens field. Work on a copy, so that self.llm keeps its value.
        return _model_with(self.llm, max_tokens=max_tokens), {}


class GoogleService(BaseLLMService):
    """Google Gemini LLM service using LangChain"""
    
    def _initialize_llm(self) -> None:
        """Initialize Google LLM"""
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            
            if not self.config.google_api_key:
                raise ConfigurationError("Google API key is required")
            
            self.llm = ChatGoogleGenerativeAI(
                google_api_key=self.config.google_api_key,
                model=self.config.google_model,
                temperature=0.7,
                verbose=self.config.langchain_verbose,
            )
        except ImportError:
            raise ConfigurationError("langchain-google-genai library not installed")
    
    def _limit_answer(self, max_tokens: int) -> Tuple[BaseLanguageModel, Dict[str, Any]]:
        # ChatGoogleGenerativeAI 0.0.1 builds generation_config from its
        # max_output_tokens field, and passes call keywords to generate_content.
        # Work on a copy, so that self.llm keeps its value.
        return _model_with(self.llm, max_output_tokens=max_tokens), {}


class OllamaService(BaseLLMService):
    """Ollama LLM service using LangChain"""
    
    def _initialize_llm(self) -> None:
        """Initialize Ollama LLM"""
        try:
            # ChatOllama comes from langchain-community. Every langchain-ollama
            # release needs langchain-core 0.2.20 or later, and the pinned
            # LangChain packages need langchain-core below 0.2.
            from langchain_community.chat_models import ChatOllama
            
            self.llm = ChatOllama(
                base_url=self.config.ollama_base_url,
                model=self.config.ollama_model,
                temperature=0.7,
                verbose=self.config.langchain_verbose,
            )
        except ImportError:
            raise ConfigurationError("langchain-community library not installed")
    
    def _limit_answer(self, max_tokens: int) -> Tuple[BaseLanguageModel, Dict[str, Any]]:
        # ChatOllama in langchain-community 0.0.10 has no num_predict field,
        # but it adds call keywords to the "options" of the request.
        return self.llm, {"num_predict": max_tokens}


class LocalLLMService(BaseLLMService):
    """Local LLM service using LangChain (HuggingFace)"""
    
    def _initialize_llm(self) -> None:
        """Initialize Local LLM"""
        try:
            from langchain_community.llms import HuggingFacePipeline
            from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
            
            # This is a placeholder implementation
            # You can customize this based on your local model setup
            model_name = getattr(self.config, 'local_model_path', 'microsoft/DialoGPT-medium')
            
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            model = AutoModelForCausalLM.from_pretrained(model_name)
            
            pipe = pipeline(
                "text-generation",
                model=model,
                tokenizer=tokenizer,
                max_length=1000,
                temperature=0.7,
            )
            
            self.llm = HuggingFacePipeline(pipeline=pipe)
        except ImportError:
            raise ConfigurationError("transformers library not installed for local LLM")
        except Exception as e:
            logger.warning(f"Failed to initialize local LLM: {str(e)}")
            raise ConfigurationError("Local LLM initialization failed")
    
    def _limit_answer(self, max_tokens: int) -> Tuple[BaseLanguageModel, Dict[str, Any]]:
        # HuggingFacePipeline in langchain-community 0.0.10 calls the pipeline
        # with the prompts only, so one call cannot set a limit. The shared
        # pipeline keeps max_length=1000 for every request.
        logger.warning("The local LLM ignores max_tokens", max_tokens=max_tokens)
        return self.llm, {}


class LangChainLLMFactory:
    """Factory for creating LangChain-based LLM services"""
    
    def __init__(self, config: Settings):
        self.config = config
        self._services = {
            LLMProvider.AZURE_OPENAI: AzureOpenAIService,
            LLMProvider.OPENAI: OpenAIService,
            LLMProvider.ANTHROPIC: AnthropicService,
            LLMProvider.GOOGLE: GoogleService,
            LLMProvider.OLLAMA: OllamaService,
            LLMProvider.LOCAL: LocalLLMService,
        }
    
    def create_llm(self, provider: str) -> BaseLLMService:
        """Create LLM service based on provider"""
        try:
            provider_enum = LLMProvider(provider)
        except ValueError:
            raise ConfigurationError(f"Unsupported LLM provider: {provider}")
        
        service_class = self._services.get(provider_enum)
        if not service_class:
            raise ConfigurationError(f"LLM service not found for provider: {provider}")
        
        return service_class(self.config)
    
    def register_service(self, provider: LLMProvider, service_class: type):
        """Register a custom LLM service"""
        self._services[provider] = service_class
    
    def list_providers(self) -> List[str]:
        """List available LLM providers"""
        return [provider.value for provider in self._services.keys()]
    
    def get_llm_instance(self, provider: str) -> BaseLanguageModel:
        """Get the underlying LangChain LLM instance"""
        service = self.create_llm(provider)
        return service.llm


# Backward compatibility alias
LLMFactory = LangChainLLMFactory
