"""
Enhanced Chat Endpoints for RAG LLM Template v2.0
Advanced chat functionality with streaming, multi-provider support, and LangChain integration
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from typing import List, Optional, AsyncGenerator
import json
from datetime import datetime

from app.generation.chat_service import EnhancedChatService
from app.schema import (
    ChatRequest,
    ChatResponse,
    StreamingChatRequest,
    ConversationResponse,
    ConversationCreate,
    ConversationHistory,
    UserResponse
)
from app.auth.auth_service import get_current_active_user
from app.dependencies import get_chat_service
from app.enums import RetrievalMode
from app.exceptions import LLMServiceError, ValidationError, RetrievalError
from app.logger import logger, log_performance
from config import settings

router = APIRouter()


@router.post("/ask", response_model=ChatResponse)
async def chat_with_rag(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    current_user: UserResponse = Depends(get_current_active_user),
    chat_service: EnhancedChatService = Depends(get_chat_service)
):
    """
    Enhanced chat endpoint with RAG capabilities
    
    Features:
    - Multi-provider LLM support (Azure OpenAI, OpenAI, Anthropic, Google, Ollama)
    - Advanced retrieval strategies (similarity, MMR, threshold-based)
    - Contextual compression and multi-query expansion
    - Performance tracking and metrics
    - Source attribution and confidence scoring
    """
    
    try:
        logger.info(f"Chat request from user {current_user.id}: {request.message[:100]}...")
        
        # Process chat request
        response = await chat_service.process_chat_request(request, current_user.id)
        
        # Log performance metrics in background
        background_tasks.add_task(
            log_performance,
            "chat_request",
            response.response_time or 0.0,
            provider=response.llm_provider,
            tokens=response.tokens_used,
            chunks=response.chunks_retrieved,
            user_id=current_user.id
        )
        
        return response
        
    except ValidationError as e:
        logger.warning(f"Validation error in chat request: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
        
    except RetrievalError as e:
        logger.error(f"Retrieval error in chat request: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Document retrieval failed: {str(e)}")
        
    except LLMServiceError as e:
        logger.error(f"LLM service error in chat request: {str(e)}")
        raise HTTPException(status_code=503, detail=f"AI service temporarily unavailable: {str(e)}")
        
    except Exception as e:
        logger.error(f"Unexpected error in chat request: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@router.post("/stream")
async def stream_chat_with_rag(
    request: StreamingChatRequest,
    current_user: UserResponse = Depends(get_current_active_user),
    chat_service: EnhancedChatService = Depends(get_chat_service)
):
    """
    Enhanced streaming chat endpoint
    
    Returns Server-Sent Events (SSE) for real-time streaming responses
    """
    
    try:
        logger.info(f"Streaming chat request from user {current_user.id}")
        
        async def generate_stream():
            try:
                # Send initial metadata
                metadata = {
                    "type": "metadata",
                    "conversation_id": request.conversation_id or "new",
                    "llm_provider": settings.llm_provider,
                    "embedding_provider": settings.embedding_provider if request.use_rag else None,
                    "rag_enabled": request.use_rag,
                    "timestamp": datetime.utcnow().isoformat()
                }
                yield f"data: {json.dumps(metadata)}\n\n"
                
                # Stream the response
                async for chunk in chat_service.process_streaming_chat_request(request, current_user.id):
                    chunk_data = {
                        "type": "chunk",
                        "content": chunk,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    yield f"data: {json.dumps(chunk_data)}\n\n"
                
                # Send completion marker
                completion = {
                    "type": "done",
                    "timestamp": datetime.utcnow().isoformat()
                }
                yield f"data: {json.dumps(completion)}\n\n"
                
            except Exception as e:
                error_data = {
                    "type": "error",
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "timestamp": datetime.utcnow().isoformat()
                }
                yield f"data: {json.dumps(error_data)}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream"
            }
        )
        
    except Exception as e:
        logger.error(f"Error in streaming chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations", response_model=List[ConversationResponse])
async def get_conversations(
    limit: int = 20,
    offset: int = 0,
    current_user: UserResponse = Depends(get_current_active_user),
    chat_service: EnhancedChatService = Depends(get_chat_service)
):
    """Get user's conversation history"""
    
    try:
        conversations = await chat_service.get_conversation_list(
            user_id=current_user.id,
            limit=limit
        )
        return conversations
        
    except Exception as e:
        logger.error(f"Error getting conversations: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(
    conversation: ConversationCreate,
    current_user: UserResponse = Depends(get_current_active_user)
):
    """Create a new conversation"""
    
    try:
        # Implementation would create conversation in database
        # For now, return a mock response
        
        conversation_response = ConversationResponse(
            id=str(datetime.utcnow().timestamp()),
            user_id=current_user.id,
            title=conversation.title or "New Conversation",
            metadata=conversation.metadata,
            message_count=0,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        logger.info(f"Created conversation {conversation_response.id} for user {current_user.id}")
        return conversation_response
        
    except Exception as e:
        logger.error(f"Error creating conversation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations/{conversation_id}/history", response_model=ConversationHistory)
async def get_conversation_history(
    conversation_id: str,
    page: int = 1,
    page_size: int = 20,
    current_user: UserResponse = Depends(get_current_active_user)
):
    """Get conversation message history"""
    
    try:
        # Implementation would get messages from database
        # For now, return a mock response
        
        return ConversationHistory(
            conversation=ConversationResponse(
                id=conversation_id,
                user_id=current_user.id,
                title="Conversation History",
                metadata={},
                message_count=0,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            ),
            messages=[],
            total_messages=0,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        logger.error(f"Error getting conversation history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: UserResponse = Depends(get_current_active_user),
    chat_service: EnhancedChatService = Depends(get_chat_service)
):
    """Delete a conversation"""
    
    try:
        success = await chat_service.delete_conversation(conversation_id, current_user.id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        return {"message": "Conversation deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting conversation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/providers")
async def get_chat_providers():
    """Get information about available chat providers"""
    
    from app.dependencies import get_available_llm_providers, get_available_embedding_providers
    
    return {
        "current_configuration": {
            "llm_provider": settings.llm_provider,
            "embedding_provider": settings.embedding_provider,
            "vector_store": settings.vector_store_type,
            "database": settings.database_type
        },
        "available_providers": {
            "llm": get_available_llm_providers(),
            "embedding": get_available_embedding_providers()
        },
        "features": {
            "streaming": True,
            "rag": True,
            "multi_query": True,
            "contextual_compression": True,
            "retrieval_modes": [mode.value for mode in RetrievalMode]
        }
    }


@router.get("/performance")
async def get_chat_performance(
    current_user: UserResponse = Depends(get_current_active_user),
    chat_service: EnhancedChatService = Depends(get_chat_service)
):
    """Get chat service performance metrics"""
    
    try:
        metrics = chat_service.get_performance_metrics()
        
        return {
            "user_id": current_user.id,
            "metrics": metrics,
            "current_providers": {
                "llm": settings.llm_provider,
                "embedding": settings.embedding_provider,
                "vector_store": settings.vector_store_type
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting performance metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/test")
async def test_chat_functionality(
    current_user: UserResponse = Depends(get_current_active_user),
    chat_service: EnhancedChatService = Depends(get_chat_service)
):
    """Test chat functionality with current configuration"""
    
    try:
        # Test basic chat without RAG
        test_request_basic = ChatRequest(
            message="Hello! This is a test message to verify the chat functionality is working correctly.",
            use_rag=False,
            temperature=0.7
        )
        
        start_time = datetime.utcnow()
        basic_response = await chat_service.process_chat_request(test_request_basic, current_user.id)
        basic_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Test RAG functionality
        test_request_rag = ChatRequest(
            message="What information is available in the knowledge base?",
            use_rag=True,
            max_chunks=3,
            similarity_threshold=0.5
        )
        
        start_time = datetime.utcnow()
        rag_response = await chat_service.process_chat_request(test_request_rag, current_user.id)
        rag_time = (datetime.utcnow() - start_time).total_seconds()
        
        return {
            "status": "success",
            "tests": {
                "basic_chat": {
                    "success": True,
                    "response_time": basic_time,
                    "response_length": len(basic_response.message),
                    "tokens_used": basic_response.tokens_used,
                    "provider": basic_response.llm_provider
                },
                "rag_chat": {
                    "success": True,
                    "response_time": rag_time,
                    "response_length": len(rag_response.message),
                    "tokens_used": rag_response.tokens_used,
                    "chunks_retrieved": rag_response.chunks_retrieved,
                    "provider": rag_response.llm_provider,
                    "embedding_provider": rag_response.embedding_provider
                }
            },
            "configuration": {
                "llm_provider": settings.llm_provider,
                "embedding_provider": settings.embedding_provider,
                "vector_store": settings.vector_store_type,
                "database": settings.database_type
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Chat functionality test failed: {str(e)}")
        return {
            "status": "failed",
            "error": str(e),
            "error_type": type(e).__name__,
            "timestamp": datetime.utcnow().isoformat()
        }


@router.post("/configure")
async def configure_chat_session(
    retrieval_mode: Optional[RetrievalMode] = None,
    max_chunks: Optional[int] = None,
    similarity_threshold: Optional[float] = None,
    temperature: Optional[float] = None,
    current_user: UserResponse = Depends(get_current_active_user)
):
    """Configure chat session parameters"""
    
    try:
        # In a real implementation, this would save user preferences
        configuration = {
            "user_id": current_user.id,
            "retrieval_mode": retrieval_mode.value if retrieval_mode else settings.retrieval_mode if hasattr(settings, 'retrieval_mode') else "similarity",
            "max_chunks": max_chunks or settings.max_chunks_returned,
            "similarity_threshold": similarity_threshold or settings.similarity_threshold,
            "temperature": temperature or 0.7,
            "updated_at": datetime.utcnow().isoformat()
        }
        
        logger.info(f"Updated chat configuration for user {current_user.id}")
        
        return {
            "message": "Chat configuration updated successfully",
            "configuration": configuration
        }
        
    except Exception as e:
        logger.error(f"Error configuring chat session: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
