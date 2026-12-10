"""
Enhanced Chat Service for RAG LLM Template v2.0
Advanced chat functionality with LangChain integration and multi-provider support
"""

from typing import List, Dict, Any, Optional, AsyncGenerator
import time
import uuid
from datetime import datetime

from app.generation.llm_factory import BaseLLMService
from app.retrieval.langchain_retriever import DocumentRetriever, EnhancedDocumentRetriever
from app.schema import (
    ChatRequest, 
    ChatResponse, 
    ChatMessage, 
    DocumentChunk,
    ConversationResponse,
    RetrievalResult
)
from app.enums import ChatRole, RetrievalMode
from app.exceptions import LLMServiceError, RetrievalError, ValidationError
from app.logger import logger, log_performance, log_llm_request
from config import Settings


class EnhancedChatService:
    """Enhanced chat service with LangChain integration and multi-provider support"""
    
    def __init__(
        self,
        llm_service: BaseLLMService,
        document_retriever: DocumentRetriever,
        use_vector_search: bool = True,
        database_session=None,
        settings: Optional[Settings] = None
    ):
        self.llm_service = llm_service
        self.document_retriever = document_retriever
        self.use_vector_search = use_vector_search
        self.database_session = database_session
        self.settings = settings
        
        # Performance tracking
        self.request_count = 0
        self.total_response_time = 0.0
        self.total_tokens_used = 0
    
    async def process_chat_request(
        self,
        request: ChatRequest,
        user_id: int
    ) -> ChatResponse:
        """Process a chat request with enhanced RAG capabilities"""
        
        start_time = time.time()
        request_id = str(uuid.uuid4())
        
        try:
            logger.info(f"Processing chat request {request_id} for user {user_id}")
            
            # Validate request
            self._validate_chat_request(request)
            
            # Get or create conversation
            conversation_id = request.conversation_id or str(uuid.uuid4())
            
            # Retrieve relevant context if RAG is enabled
            retrieval_result = None
            if request.use_rag and self.use_vector_search:
                retrieval_result = await self._retrieve_context(
                    query=request.message,
                    user_id=user_id,
                    document_ids=request.document_ids,
                    retrieval_mode=request.retrieval_mode or RetrievalMode.SIMILARITY,
                    max_chunks=request.max_chunks or self.settings.max_chunks_returned,
                    similarity_threshold=request.similarity_threshold or self.settings.similarity_threshold
                )
            
            # Build conversation context
            conversation_messages = await self._build_conversation_context(
                conversation_id=conversation_id,
                current_message=request.message,
                retrieval_result=retrieval_result,
                user_id=user_id
            )
            
            # Generate response using LLM
            llm_start_time = time.time()
            response_text = await self.llm_service.generate_response(
                messages=conversation_messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature or 0.7
            )
            llm_response_time = time.time() - llm_start_time
            
            # Calculate metrics
            tokens_used = self._estimate_token_count(response_text)
            total_response_time = time.time() - start_time
            
            # Log performance
            log_llm_request(
                provider=self.settings.llm_provider if self.settings else "unknown",
                model=getattr(self.llm_service, 'model_name', 'unknown'),
                tokens=tokens_used,
                response_time=llm_response_time,
                success=True
            )
            
            # Create message ID and save to database
            message_id = str(uuid.uuid4())
            await self._save_chat_message(
                conversation_id=conversation_id,
                message_id=message_id,
                user_message=request.message,
                assistant_response=response_text,
                user_id=user_id,
                retrieval_result=retrieval_result
            )
            
            # Build response
            response = ChatResponse(
                message=response_text,
                conversation_id=conversation_id,
                message_id=message_id,
                sources=retrieval_result.chunks if retrieval_result else [],
                metadata={
                    "request_id": request_id,
                    "retrieval_mode": request.retrieval_mode.value if request.retrieval_mode else None,
                    "rag_enabled": request.use_rag,
                    "context_compression": request.enable_compression,
                    "multi_query": request.enable_multi_query
                },
                llm_provider=self.settings.llm_provider if self.settings else None,
                embedding_provider=self.settings.embedding_provider if self.settings else None,
                response_time=total_response_time,
                tokens_used=tokens_used,
                chunks_retrieved=len(retrieval_result.chunks) if retrieval_result else 0,
                confidence_score=self._calculate_confidence_score(retrieval_result),
                source_relevance=self._calculate_source_relevance(retrieval_result)
            )
            
            # Update performance metrics
            self._update_performance_metrics(total_response_time, tokens_used)
            
            logger.info(f"Chat request {request_id} completed in {total_response_time:.3f}s")
            return response
            
        except Exception as e:
            error_time = time.time() - start_time
            logger.error(f"Chat request {request_id} failed after {error_time:.3f}s: {str(e)}")
            
            # Log failed LLM request
            log_llm_request(
                provider=self.settings.llm_provider if self.settings else "unknown",
                model=getattr(self.llm_service, 'model_name', 'unknown'),
                tokens=0,
                response_time=error_time,
                success=False
            )
            
            raise LLMServiceError(f"Failed to process chat request: {str(e)}")
    
    async def process_streaming_chat_request(
        self,
        request: ChatRequest,
        user_id: int
    ) -> AsyncGenerator[str, None]:
        """Process a streaming chat request"""
        
        start_time = time.time()
        request_id = str(uuid.uuid4())
        
        try:
            logger.info(f"Processing streaming chat request {request_id} for user {user_id}")
            
            # Validate request
            self._validate_chat_request(request)
            
            # Get or create conversation
            conversation_id = request.conversation_id or str(uuid.uuid4())
            
            # Retrieve relevant context if RAG is enabled
            retrieval_result = None
            if request.use_rag and self.use_vector_search:
                retrieval_result = await self._retrieve_context(
                    query=request.message,
                    user_id=user_id,
                    document_ids=request.document_ids,
                    retrieval_mode=request.retrieval_mode or RetrievalMode.SIMILARITY,
                    max_chunks=request.max_chunks or self.settings.max_chunks_returned,
                    similarity_threshold=request.similarity_threshold or self.settings.similarity_threshold
                )
            
            # Build conversation context
            conversation_messages = await self._build_conversation_context(
                conversation_id=conversation_id,
                current_message=request.message,
                retrieval_result=retrieval_result,
                user_id=user_id
            )
            
            # Generate streaming response
            full_response = ""
            async for chunk in self.llm_service.generate_streaming_response(
                messages=conversation_messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature or 0.7
            ):
                full_response += chunk
                yield chunk
            
            # Save complete response to database
            message_id = str(uuid.uuid4())
            await self._save_chat_message(
                conversation_id=conversation_id,
                message_id=message_id,
                user_message=request.message,
                assistant_response=full_response,
                user_id=user_id,
                retrieval_result=retrieval_result
            )
            
            total_time = time.time() - start_time
            tokens_used = self._estimate_token_count(full_response)
            
            # Log performance
            log_llm_request(
                provider=self.settings.llm_provider if self.settings else "unknown",
                model=getattr(self.llm_service, 'model_name', 'unknown'),
                tokens=tokens_used,
                response_time=total_time,
                success=True
            )
            
            logger.info(f"Streaming chat request {request_id} completed in {total_time:.3f}s")
            
        except Exception as e:
            error_time = time.time() - start_time
            logger.error(f"Streaming chat request {request_id} failed after {error_time:.3f}s: {str(e)}")
            raise LLMServiceError(f"Failed to process streaming chat request: {str(e)}")
    
    async def _retrieve_context(
        self,
        query: str,
        user_id: int,
        document_ids: Optional[List[str]] = None,
        retrieval_mode: RetrievalMode = RetrievalMode.SIMILARITY,
        max_chunks: int = 5,
        similarity_threshold: float = 0.7
    ) -> RetrievalResult:
        """Retrieve relevant context for the query"""
        
        retrieval_start_time = time.time()
        
        try:
            # Use enhanced retriever if available
            if isinstance(self.document_retriever, EnhancedDocumentRetriever):
                # Set retrieval mode
                self.document_retriever.retrieval_mode = retrieval_mode
                documents = await self.document_retriever.aget_relevant_documents(query)
                
                # Convert LangChain documents to our format
                chunks = []
                for doc in documents:
                    chunk = DocumentChunk(
                        id=doc.metadata.get("id", str(uuid.uuid4())),
                        document_id=doc.metadata.get("document_id", "unknown"),
                        content=doc.page_content,
                        metadata=doc.metadata,
                        chunk_index=doc.metadata.get("chunk_index", 0),
                        score=doc.metadata.get("score", 0.0)
                    )
                    chunks.append(chunk)
            else:
                # Use legacy retriever
                chunks = await self.document_retriever.retrieve_relevant_chunks(
                    query=query,
                    user_id=user_id,
                    document_ids=document_ids,
                    max_chunks=max_chunks,
                    similarity_threshold=similarity_threshold
                )
            
            retrieval_time = time.time() - retrieval_start_time
            
            logger.info(f"Retrieved {len(chunks)} chunks in {retrieval_time:.3f}s")
            
            return RetrievalResult(
                chunks=chunks,
                query=query,
                retrieval_mode=retrieval_mode,
                total_chunks_found=len(chunks),
                retrieval_time=retrieval_time,
                metadata={
                    "similarity_threshold": similarity_threshold,
                    "max_chunks_requested": max_chunks
                }
            )
            
        except Exception as e:
            logger.error(f"Retrieval failed: {str(e)}")
            raise RetrievalError(f"Failed to retrieve context: {str(e)}", query=query)
    
    async def _build_conversation_context(
        self,
        conversation_id: str,
        current_message: str,
        retrieval_result: Optional[RetrievalResult] = None,
        user_id: int = None
    ) -> List[Dict[str, str]]:
        """Build conversation context with system prompt and history"""
        
        messages = []
        
        # System prompt
        system_prompt = self._build_system_prompt(retrieval_result)
        messages.append({"role": "system", "content": system_prompt})
        
        # Add conversation history (last few messages)
        try:
            conversation_history = await self._get_conversation_history(
                conversation_id, 
                limit=5  # Last 5 exchanges
            )
            messages.extend(conversation_history)
        except Exception as e:
            logger.warning(f"Failed to retrieve conversation history: {str(e)}")
        
        # Add current user message
        messages.append({"role": "user", "content": current_message})
        
        return messages
    
    def _build_system_prompt(self, retrieval_result: Optional[RetrievalResult] = None) -> str:
        """Build system prompt with context"""
        
        base_prompt = """You are a helpful AI assistant. Provide accurate, helpful, and concise responses based on the information available to you."""
        
        if retrieval_result and retrieval_result.chunks:
            context = self.document_retriever.format_chunks_for_context(retrieval_result.chunks)
            
            rag_prompt = f"""
{base_prompt}

You have access to the following relevant information from the knowledge base:

{context}

Use this information to answer questions when relevant, but also use your general knowledge when appropriate. Always cite your sources when using information from the knowledge base. If the provided information doesn't fully answer the question, say so and provide the best answer you can based on available information.
"""
            return rag_prompt
        
        return base_prompt
    
    async def _get_conversation_history(
        self, 
        conversation_id: str, 
        limit: int = 5
    ) -> List[Dict[str, str]]:
        """Get recent conversation history"""
        
        if not self.database_session:
            return []
        
        try:
            # This would query the database for recent messages
            # Implementation depends on your database setup
            # For now, return empty list
            return []
        except Exception as e:
            logger.warning(f"Failed to get conversation history: {str(e)}")
            return []
    
    async def _save_chat_message(
        self,
        conversation_id: str,
        message_id: str,
        user_message: str,
        assistant_response: str,
        user_id: int,
        retrieval_result: Optional[RetrievalResult] = None
    ):
        """Save chat message to database"""
        
        if not self.database_session:
            logger.warning("No database session available, skipping message save")
            return
        
        try:
            # Implementation would save messages to database
            # This is a placeholder for the actual implementation
            logger.debug(f"Saved message {message_id} for conversation {conversation_id}")
        except Exception as e:
            logger.error(f"Failed to save chat message: {str(e)}")
    
    def _validate_chat_request(self, request: ChatRequest):
        """Validate chat request"""
        
        if not request.message.strip():
            raise ValidationError("Message cannot be empty")
        
        if len(request.message) > 10000:
            raise ValidationError("Message too long (max 10000 characters)")
        
        if request.document_ids and len(request.document_ids) > 50:
            raise ValidationError("Too many document IDs (max 50)")
        
        if request.max_chunks and (request.max_chunks < 1 or request.max_chunks > 20):
            raise ValidationError("max_chunks must be between 1 and 20")
        
        if request.similarity_threshold and (request.similarity_threshold < 0 or request.similarity_threshold > 1):
            raise ValidationError("similarity_threshold must be between 0 and 1")
    
    def _calculate_confidence_score(self, retrieval_result: Optional[RetrievalResult]) -> Optional[float]:
        """Calculate confidence score based on retrieval results"""
        
        if not retrieval_result or not retrieval_result.chunks:
            return None
        
        # Simple confidence calculation based on top chunk scores
        top_scores = [chunk.score for chunk in retrieval_result.chunks[:3] if chunk.score is not None]
        
        if not top_scores:
            return None
        
        # Average of top scores, weighted by position
        weights = [0.5, 0.3, 0.2][:len(top_scores)]
        weighted_score = sum(score * weight for score, weight in zip(top_scores, weights))
        
        return min(weighted_score, 1.0)
    
    def _calculate_source_relevance(self, retrieval_result: Optional[RetrievalResult]) -> Optional[float]:
        """Calculate source relevance score"""
        
        if not retrieval_result or not retrieval_result.chunks:
            return None
        
        # Simple relevance calculation
        scores = [chunk.score for chunk in retrieval_result.chunks if chunk.score is not None]
        return sum(scores) / len(scores) if scores else None
    
    def _estimate_token_count(self, text: str) -> int:
        """Estimate token count for text"""
        # Simple estimation: ~4 characters per token
        return len(text) // 4
    
    def _update_performance_metrics(self, response_time: float, tokens_used: int):
        """Update performance metrics"""
        self.request_count += 1
        self.total_response_time += response_time
        self.total_tokens_used += tokens_used
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics"""
        if self.request_count == 0:
            return {
                "total_requests": 0,
                "avg_response_time": 0.0,
                "avg_tokens_per_request": 0.0,
                "total_tokens_used": 0
            }
        
        return {
            "total_requests": self.request_count,
            "avg_response_time": self.total_response_time / self.request_count,
            "avg_tokens_per_request": self.total_tokens_used / self.request_count,
            "total_tokens_used": self.total_tokens_used
        }
    
    async def get_conversation_list(self, user_id: int, limit: int = 20) -> List[ConversationResponse]:
        """Get list of conversations for a user"""
        
        if not self.database_session:
            return []
        
        try:
            # Implementation would query database for user's conversations
            # This is a placeholder
            return []
        except Exception as e:
            logger.error(f"Failed to get conversation list: {str(e)}")
            return []
    
    async def delete_conversation(self, conversation_id: str, user_id: int) -> bool:
        """Delete a conversation"""
        
        if not self.database_session:
            return False
        
        try:
            # Implementation would delete conversation from database
            # This is a placeholder
            logger.info(f"Deleted conversation {conversation_id} for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete conversation: {str(e)}")
            return False


# Legacy compatibility alias
ChatService = EnhancedChatService
