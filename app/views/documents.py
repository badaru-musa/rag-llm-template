"""
Enhanced Document Management Endpoints for RAG LLM Template v2.0
File upload, processing, and document management with multi-provider support
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, Form, status
from fastapi.responses import FileResponse
from typing import List, Optional, Dict, Any
import uuid
import shutil
import tempfile
import os
from pathlib import Path
from datetime import datetime
import asyncio

from app.schema import (
    DocumentResponse,
    DocumentCreate,
    DocumentUpdate,
    DocumentUploadResponse,
    DocumentStats,
    BatchUploadResponse,
    UserResponse,
    DocumentChunk
)
from app.enums import DocumentStatus, FileType, ChunkingStrategy
from app.auth.auth_service import get_current_active_user, require_user
from app.ingestion.document_processor import DocumentProcessor
from app.retrieval.vector_store_factory import BaseVectorStore
from app.embeddings.embedding_factory import BaseEmbeddingService
from app.dependencies import get_document_processor, get_vector_store, get_embedding_service
from app.exceptions import DocumentProcessingError, ValidationError, FileUploadError
from app.logger import logger, log_document_processing, log_performance
from config import settings

router = APIRouter()


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    metadata: Optional[str] = Form("{}"),  # JSON string
    chunking_strategy: Optional[ChunkingStrategy] = Form(ChunkingStrategy.FIXED_SIZE),
    chunk_size: Optional[int] = Form(None),
    chunk_overlap: Optional[int] = Form(None),
    current_user: UserResponse = Depends(require_user()),
    document_processor: DocumentProcessor = Depends(get_document_processor),
    vector_store: BaseVectorStore = Depends(get_vector_store),
    embedding_service: BaseEmbeddingService = Depends(get_embedding_service)
):
    """
    Upload and process a document
    
    Supports multiple file formats:
    - PDF (.pdf)
    - Text files (.txt, .md)
    - Word documents (.docx)
    - HTML (.html)
    - XML (.xml)
    - CSV (.csv)
    - JSON (.json)
    
    Features:
    - Multiple chunking strategies
    - Configurable chunk size and overlap
    - Background processing
    - Vector embedding generation
    - Progress tracking
    """
    
    try:
        logger.info(f"Document upload started by user {current_user.id}: {file.filename}")
        
        # Validate file
        await _validate_upload_file(file)
        
        # Parse metadata
        import json
        try:
            doc_metadata = json.loads(metadata) if metadata != "{}" else {}
        except json.JSONDecodeError:
            raise ValidationError("Invalid metadata JSON format")
        
        # Generate document ID
        document_id = str(uuid.uuid4())
        
        # Create document response
        document_response = DocumentResponse(
            id=document_id,
            user_id=current_user.id,
            title=title or file.filename or "Untitled Document",
            description=description,
            file_type=_detect_file_type_from_filename(file.filename),
            status=DocumentStatus.PENDING,
            metadata={
                **doc_metadata,
                "original_filename": file.filename,
                "content_type": file.content_type,
                "upload_timestamp": datetime.utcnow().isoformat(),
                "chunking_strategy": chunking_strategy.value,
                "chunk_size": chunk_size or settings.chunk_size,
                "chunk_overlap": chunk_overlap or settings.chunk_overlap
            },
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        # Save uploaded file
        file_path = await _save_uploaded_file(file, document_id)
        document_response.file_path = file_path
        document_response.file_size = os.path.getsize(file_path)
        
        # Start background processing
        background_tasks.add_task(
            _process_document_background,
            document_id=document_id,
            file_path=file_path,
            user_id=current_user.id,
            document_metadata=document_response.metadata,
            document_processor=document_processor,
            vector_store=vector_store,
            embedding_service=embedding_service,
            chunk_size=chunk_size or settings.chunk_size,
            chunk_overlap=chunk_overlap or settings.chunk_overlap,
            chunking_strategy=chunking_strategy
        )
        
        logger.info(f"Document upload completed: {document_id}, processing started")
        
        return DocumentUploadResponse(
            document_id=document_id,
            message="Document uploaded successfully and processing started",
            status=DocumentStatus.PROCESSING,
            processing_started=True
        )
        
    except ValidationError as e:
        logger.warning(f"Document upload validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
        
    except FileUploadError as e:
        logger.error(f"File upload error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        logger.error(f"Document upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Document upload failed")


@router.post("/batch-upload", response_model=BatchUploadResponse)
async def batch_upload_documents(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    chunking_strategy: Optional[ChunkingStrategy] = Form(ChunkingStrategy.FIXED_SIZE),
    chunk_size: Optional[int] = Form(None),
    chunk_overlap: Optional[int] = Form(None),
    current_user: UserResponse = Depends(require_user()),
    document_processor: DocumentProcessor = Depends(get_document_processor),
    vector_store: BaseVectorStore = Depends(get_vector_store),
    embedding_service: BaseEmbeddingService = Depends(get_embedding_service)
):
    """
    Upload multiple documents in batch
    
    Processes up to 20 files simultaneously with progress tracking.
    """
    
    try:
        if len(files) > 20:
            raise ValidationError("Maximum 20 files allowed per batch")
        
        logger.info(f"Batch upload started by user {current_user.id}: {len(files)} files")
        
        batch_id = str(uuid.uuid4())
        successful_uploads = []
        failed_uploads = []
        
        for file in files:
            try:
                # Validate each file
                await _validate_upload_file(file)
                
                # Generate document ID
                document_id = str(uuid.uuid4())
                
                # Save file
                file_path = await _save_uploaded_file(file, document_id)
                
                # Start processing in background
                background_tasks.add_task(
                    _process_document_background,
                    document_id=document_id,
                    file_path=file_path,
                    user_id=current_user.id,
                    document_metadata={
                        "original_filename": file.filename,
                        "content_type": file.content_type,
                        "batch_id": batch_id,
                        "chunking_strategy": chunking_strategy.value,
                        "chunk_size": chunk_size or settings.chunk_size,
                        "chunk_overlap": chunk_overlap or settings.chunk_overlap
                    },
                    document_processor=document_processor,
                    vector_store=vector_store,
                    embedding_service=embedding_service,
                    chunk_size=chunk_size or settings.chunk_size,
                    chunk_overlap=chunk_overlap or settings.chunk_overlap,
                    chunking_strategy=chunking_strategy
                )
                
                successful_uploads.append(document_id)
                
            except Exception as e:
                failed_uploads.append({
                    "filename": file.filename,
                    "error": str(e)
                })
        
        logger.info(f"Batch upload completed: {len(successful_uploads)} successful, {len(failed_uploads)} failed")
        
        return BatchUploadResponse(
            batch_id=batch_id,
            total_files=len(files),
            successful_uploads=successful_uploads,
            failed_uploads=failed_uploads,
            processing_status="started"
        )
        
    except ValidationError as e:
        logger.warning(f"Batch upload validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
        
    except Exception as e:
        logger.error(f"Batch upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Batch upload failed")


@router.get("/", response_model=List[DocumentResponse])
async def list_documents(
    limit: int = 20,
    offset: int = 0,
    status_filter: Optional[DocumentStatus] = None,
    file_type_filter: Optional[FileType] = None,
    current_user: UserResponse = Depends(get_current_active_user)
):
    """
    List user's documents with filtering and pagination
    """
    
    try:
        # In a real implementation, this would query the database
        # For now, return empty list
        
        logger.info(f"Document list requested by user {current_user.id}")
        
        return []
        
    except Exception as e:
        logger.error(f"Error listing documents: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve documents")


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user: UserResponse = Depends(get_current_active_user)
):
    """
    Get document by ID
    """
    
    try:
        # In a real implementation, this would query the database
        # For now, return a mock response
        
        logger.info(f"Document {document_id} requested by user {current_user.id}")
        
        # Mock document response
        document = DocumentResponse(
            id=document_id,
            user_id=current_user.id,
            title="Sample Document",
            description="A sample document for demonstration",
            file_type=FileType.PDF,
            status=DocumentStatus.COMPLETED,
            metadata={},
            chunk_count=5,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        return document
        
    except Exception as e:
        logger.error(f"Error getting document {document_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve document")


@router.put("/{document_id}", response_model=DocumentResponse)
async def update_document(
    document_id: str,
    document_update: DocumentUpdate,
    current_user: UserResponse = Depends(get_current_active_user)
):
    """
    Update document metadata
    """
    
    try:
        # In a real implementation, this would update the database
        # For now, return updated mock response
        
        logger.info(f"Document {document_id} updated by user {current_user.id}")
        
        updated_document = DocumentResponse(
            id=document_id,
            user_id=current_user.id,
            title=document_update.title or "Updated Document",
            description=document_update.description,
            file_type=FileType.PDF,
            status=DocumentStatus.COMPLETED,
            metadata=document_update.metadata or {},
            updated_at=datetime.utcnow(),
            created_at=datetime.utcnow()
        )
        
        return updated_document
        
    except Exception as e:
        logger.error(f"Error updating document {document_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update document")


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user: UserResponse = Depends(get_current_active_user),
    vector_store: BaseVectorStore = Depends(get_vector_store)
):
    """
    Delete document and its chunks from vector store
    """
    
    try:
        logger.info(f"Document {document_id} deletion requested by user {current_user.id}")
        
        # Delete from vector store
        try:
            # In a real implementation, you would get chunk IDs from database
            # and delete them from vector store
            # await vector_store.delete_documents([document_id])
            pass
        except Exception as e:
            logger.warning(f"Error deleting document from vector store: {str(e)}")
        
        # Delete file from filesystem
        try:
            # In a real implementation, get file path from database
            # file_path = document.file_path
            # if file_path and os.path.exists(file_path):
            #     os.remove(file_path)
            pass
        except Exception as e:
            logger.warning(f"Error deleting file: {str(e)}")
        
        # Delete from database
        # In a real implementation, delete record from database
        
        logger.info(f"Document {document_id} deleted successfully")
        
        return {
            "message": "Document deleted successfully",
            "document_id": document_id,
            "deleted_at": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error deleting document {document_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete document")


@router.get("/{document_id}/chunks", response_model=List[DocumentChunk])
async def get_document_chunks(
    document_id: str,
    limit: int = 20,
    offset: int = 0,
    current_user: UserResponse = Depends(get_current_active_user)
):
    """
    Get document chunks with pagination
    """
    
    try:
        # In a real implementation, this would query chunks from database/vector store
        # For now, return empty list
        
        logger.info(f"Document {document_id} chunks requested by user {current_user.id}")
        
        return []
        
    except Exception as e:
        logger.error(f"Error getting document chunks: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve document chunks")


@router.get("/{document_id}/status")
async def get_document_status(
    document_id: str,
    current_user: UserResponse = Depends(get_current_active_user)
):
    """
    Get document processing status
    """
    
    try:
        # In a real implementation, this would check processing status
        # For now, return mock status
        
        return {
            "document_id": document_id,
            "status": DocumentStatus.COMPLETED.value,
            "progress": 100,
            "message": "Document processing completed successfully",
            "chunks_created": 5,
            "processing_time": 15.5,
            "last_updated": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting document status: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get document status")


@router.post("/{document_id}/reprocess")
async def reprocess_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    chunking_strategy: Optional[ChunkingStrategy] = None,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
    current_user: UserResponse = Depends(get_current_active_user),
    document_processor: DocumentProcessor = Depends(get_document_processor),
    vector_store: BaseVectorStore = Depends(get_vector_store),
    embedding_service: BaseEmbeddingService = Depends(get_embedding_service)
):
    """
    Reprocess document with new parameters
    """
    
    try:
        logger.info(f"Document {document_id} reprocessing requested by user {current_user.id}")
        
        # In a real implementation, you would:
        # 1. Get document from database
        # 2. Verify user ownership
        # 3. Delete existing chunks from vector store
        # 4. Start reprocessing with new parameters
        
        # For now, just return success message
        return {
            "message": "Document reprocessing started",
            "document_id": document_id,
            "new_parameters": {
                "chunking_strategy": chunking_strategy.value if chunking_strategy else None,
                "chunk_size": chunk_size,
                "chunk_overlap": chunk_overlap
            },
            "started_at": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error reprocessing document {document_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to reprocess document")


@router.get("/{document_id}/download")
async def download_document(
    document_id: str,
    current_user: UserResponse = Depends(get_current_active_user)
):
    """
    Download original document file
    """
    
    try:
        # In a real implementation, this would:
        # 1. Get document from database
        # 2. Verify user ownership
        # 3. Return file response
        
        logger.info(f"Document {document_id} download requested by user {current_user.id}")
        
        # For now, return error since we don't have actual files
        raise HTTPException(
            status_code=404,
            detail="Document file not found"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading document {document_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to download document")


@router.get("/stats/overview", response_model=DocumentStats)
async def get_document_stats(
    current_user: UserResponse = Depends(get_current_active_user)
):
    """
    Get document statistics for the user
    """
    
    try:
        # In a real implementation, this would aggregate data from database
        # For now, return mock stats
        
        stats = DocumentStats(
            total_documents=0,
            documents_by_status={
                DocumentStatus.PENDING: 0,
                DocumentStatus.PROCESSING: 0,
                DocumentStatus.COMPLETED: 0,
                DocumentStatus.FAILED: 0
            },
            documents_by_type={
                FileType.PDF: 0,
                FileType.TXT: 0,
                FileType.DOCX: 0,
                FileType.MD: 0,
                FileType.HTML: 0,
                FileType.XML: 0,
                FileType.CSV: 0,
                FileType.JSON: 0
            },
            total_chunks=0,
            avg_chunks_per_document=0.0,
            total_size_bytes=0
        )
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting document stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get document statistics")


# Helper functions

async def _validate_upload_file(file: UploadFile):
    """Validate uploaded file"""
    
    if not file.filename:
        raise FileUploadError("No filename provided")
    
    # Check file extension
    allowed_extensions = [".pdf", ".txt", ".docx", ".doc", ".md", ".html", ".htm", ".xml", ".csv", ".json"]
    file_extension = Path(file.filename).suffix.lower()
    
    if file_extension not in allowed_extensions:
        raise FileUploadError(f"File type not supported: {file_extension}")
    
    # Check file size (read content to get actual size)
    content = await file.read()
    file_size = len(content)
    
    # Reset file position
    await file.seek(0)
    
    if file_size == 0:
        raise FileUploadError("File is empty")
    
    max_size = getattr(settings, 'max_file_size', 10 * 1024 * 1024)  # 10MB default
    if file_size > max_size:
        raise FileUploadError(f"File size {file_size} exceeds maximum allowed size {max_size}")


def _detect_file_type_from_filename(filename: str) -> FileType:
    """Detect file type from filename"""
    
    extension = Path(filename).suffix.lower()
    
    type_mapping = {
        '.pdf': FileType.PDF,
        '.txt': FileType.TXT,
        '.docx': FileType.DOCX,
        '.doc': FileType.DOCX,
        '.md': FileType.MD,
        '.markdown': FileType.MD,
        '.html': FileType.HTML,
        '.htm': FileType.HTML,
        '.xml': FileType.XML,
        '.csv': FileType.CSV,
        '.json': FileType.JSON,
    }
    
    return type_mapping.get(extension, FileType.TXT)


async def _save_uploaded_file(file: UploadFile, document_id: str) -> str:
    """Save uploaded file to disk"""
    
    # Create upload directory
    upload_dir = Path("data/uploads")
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename
    file_extension = Path(file.filename).suffix
    filename = f"{document_id}{file_extension}"
    file_path = upload_dir / filename
    
    # Save file
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    return str(file_path)


async def _process_document_background(
    document_id: str,
    file_path: str,
    user_id: int,
    document_metadata: Dict[str, Any],
    document_processor: DocumentProcessor,
    vector_store: BaseVectorStore,
    embedding_service: BaseEmbeddingService,
    chunk_size: int,
    chunk_overlap: int,
    chunking_strategy: ChunkingStrategy
):
    """Background task to process document"""
    
    try:
        logger.info(f"Starting background processing for document {document_id}")
        
        # Update processor settings
        document_processor.chunk_size = chunk_size
        document_processor.chunk_overlap = chunk_overlap
        document_processor.chunking_strategy = chunking_strategy
        document_processor.embedding_service = embedding_service
        
        # Process document
        content, chunks = await document_processor.process_document(
            file_path=file_path,
            document_id=document_id,
            user_id=user_id,
            metadata=document_metadata
        )
        
        # Add chunks to vector store
        if chunks:
            documents = [chunk.content for chunk in chunks]
            metadatas = [chunk.metadata for chunk in chunks]
            ids = [chunk.id for chunk in chunks]
            
            await vector_store.add_documents(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Added {len(chunks)} chunks to vector store for document {document_id}")
        
        # Update document status in database
        # In a real implementation, this would update the database record
        logger.info(f"Document {document_id} processing completed successfully")
        
    except Exception as e:
        logger.error(f"Document {document_id} processing failed: {str(e)}")
        
        # Update document status to failed in database
        # In a real implementation, this would update the database record with error details
