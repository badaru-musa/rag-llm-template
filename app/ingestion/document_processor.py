"""
Enhanced Document Processor for RAG LLM Template v2.0
Advanced document processing with multiple formats and chunking strategies
"""

from typing import List, Dict, Any, Optional, Tuple
import uuid
import hashlib
import asyncio
from pathlib import Path
import tempfile
import os
from datetime import datetime

from app.embeddings.embedding_factory import BaseEmbeddingService
from app.enums import FileType, DocumentStatus, ChunkingStrategy
from app.exceptions import DocumentProcessingError, ValidationError
from app.schema import DocumentChunk
from app.logger import logger, log_document_processing, log_performance
from config import Settings


class DocumentProcessor:
    """Enhanced document processor with multiple format support and chunking strategies"""
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        embedding_service: Optional[BaseEmbeddingService] = None,
        chunking_strategy: ChunkingStrategy = ChunkingStrategy.FIXED_SIZE
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.embedding_service = embedding_service
        self.chunking_strategy = chunking_strategy
        
        # Supported file types and their processors
        self.processors = {
            FileType.PDF: self._process_pdf,
            FileType.TXT: self._process_txt,
            FileType.DOCX: self._process_docx,
            FileType.MD: self._process_markdown,
            FileType.HTML: self._process_html,
            FileType.XML: self._process_xml,
            FileType.CSV: self._process_csv,
            FileType.JSON: self._process_json,
        }
    
    async def process_document(
        self,
        file_path: str,
        document_id: str,
        user_id: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, List[DocumentChunk]]:
        """
        Process a document and return extracted content and chunks
        
        Returns:
            Tuple of (extracted_content, chunks)
        """
        
        start_time = asyncio.get_event_loop().time()
        
        try:
            logger.info(f"Processing document {document_id}: {file_path}")
            log_document_processing(document_id, "started")
            
            # Validate file
            await self._validate_file(file_path)
            
            # Detect file type
            file_type = self._detect_file_type(file_path)
            
            # Extract content
            log_document_processing(document_id, "extracting_content", file_type=file_type.value)
            content = await self._extract_content(file_path, file_type)
            
            if not content.strip():
                raise DocumentProcessingError(
                    "No content extracted from document",
                    document_id=document_id,
                    stage="content_extraction"
                )
            
            # Create chunks
            log_document_processing(document_id, "creating_chunks")
            chunks = await self._create_chunks(
                content=content,
                metadata={
                    **(metadata or {}),
                    "document_id": document_id,
                    "user_id": user_id,
                    "file_type": file_type.value,
                    "chunk_size": self.chunk_size,
                    "chunk_overlap": self.chunk_overlap,
                    "chunking_strategy": self.chunking_strategy.value,
                    "processed_at": datetime.utcnow().isoformat()
                }
            )
            
            processing_time = asyncio.get_event_loop().time() - start_time
            
            # Log performance
            log_performance(
                "document_processing",
                processing_time,
                document_id=document_id,
                file_type=file_type.value,
                content_length=len(content),
                chunk_count=len(chunks)
            )
            
            log_document_processing(
                document_id,
                "completed",
                chunk_count=len(chunks),
                processing_time=processing_time
            )
            
            logger.info(f"Document {document_id} processed successfully: {len(chunks)} chunks created")
            
            return content, chunks
            
        except DocumentProcessingError:
            processing_time = asyncio.get_event_loop().time() - start_time
            log_document_processing(document_id, "failed", success=False, processing_time=processing_time)
            raise
        except Exception as e:
            processing_time = asyncio.get_event_loop().time() - start_time
            error_msg = f"Document processing failed: {str(e)}"
            logger.error(f"Document {document_id}: {error_msg}")
            log_document_processing(document_id, "failed", success=False, processing_time=processing_time)
            raise DocumentProcessingError(error_msg, document_id=document_id, stage="processing")
    
    async def _validate_file(self, file_path: str):
        """Validate file exists and is readable"""
        
        path = Path(file_path)
        
        if not path.exists():
            raise DocumentProcessingError(f"File not found: {file_path}", stage="validation")
        
        if not path.is_file():
            raise DocumentProcessingError(f"Path is not a file: {file_path}", stage="validation")
        
        # Check file size (10MB limit by default)
        file_size = path.stat().st_size
        max_size = getattr(self, 'max_file_size', 10 * 1024 * 1024)  # 10MB
        
        if file_size > max_size:
            raise DocumentProcessingError(
                f"File too large: {file_size} bytes (max: {max_size})",
                stage="validation"
            )
        
        if file_size == 0:
            raise DocumentProcessingError("File is empty", stage="validation")
    
    def _detect_file_type(self, file_path: str) -> FileType:
        """Detect file type from extension"""
        
        extension = Path(file_path).suffix.lower()
        
        type_mapping = {
            '.pdf': FileType.PDF,
            '.txt': FileType.TXT,
            '.docx': FileType.DOCX,
            '.doc': FileType.DOCX,  # Treat .doc as .docx
            '.md': FileType.MD,
            '.markdown': FileType.MD,
            '.html': FileType.HTML,
            '.htm': FileType.HTML,
            '.xml': FileType.XML,
            '.csv': FileType.CSV,
            '.json': FileType.JSON,
        }
        
        file_type = type_mapping.get(extension)
        
        if not file_type:
            raise DocumentProcessingError(
                f"Unsupported file type: {extension}",
                stage="file_type_detection"
            )
        
        return file_type
    
    async def _extract_content(self, file_path: str, file_type: FileType) -> str:
        """Extract content from file based on type"""
        
        processor = self.processors.get(file_type)
        
        if not processor:
            raise DocumentProcessingError(
                f"No processor available for file type: {file_type.value}",
                file_type=file_type.value,
                stage="content_extraction"
            )
        
        return await processor(file_path)
    
    async def _process_pdf(self, file_path: str) -> str:
        """Process PDF files"""
        try:
            import PyPDF2
            
            content = []
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            content.append(f"[Page {page_num + 1}]\n{page_text}")
                    except Exception as e:
                        logger.warning(f"Error extracting page {page_num + 1}: {str(e)}")
                        continue
            
            return "\n\n".join(content)
            
        except ImportError:
            raise DocumentProcessingError(
                "PyPDF2 library not available for PDF processing",
                stage="pdf_processing"
            )
        except Exception as e:
            raise DocumentProcessingError(
                f"PDF processing failed: {str(e)}",
                stage="pdf_processing"
            )
    
    async def _process_txt(self, file_path: str) -> str:
        """Process text files"""
        try:
            # Try different encodings
            encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        return file.read()
                except UnicodeDecodeError:
                    continue
            
            raise DocumentProcessingError(
                "Could not decode text file with any supported encoding",
                stage="text_processing"
            )
            
        except Exception as e:
            raise DocumentProcessingError(
                f"Text processing failed: {str(e)}",
                stage="text_processing"
            )
    
    async def _process_docx(self, file_path: str) -> str:
        """Process Word documents"""
        try:
            from docx import Document
            
            doc = Document(file_path)
            content = []
            
            # Extract paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    content.append(paragraph.text)
            
            # Extract tables
            for table in doc.tables:
                table_content = []
                for row in table.rows:
                    row_content = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_content.append(cell.text.strip())
                    if row_content:
                        table_content.append(" | ".join(row_content))
                
                if table_content:
                    content.append("\n[Table]\n" + "\n".join(table_content))
            
            return "\n\n".join(content)
            
        except ImportError:
            raise DocumentProcessingError(
                "python-docx library not available for DOCX processing",
                stage="docx_processing"
            )
        except Exception as e:
            raise DocumentProcessingError(
                f"DOCX processing failed: {str(e)}",
                stage="docx_processing"
            )
    
    async def _process_markdown(self, file_path: str) -> str:
        """Process Markdown files"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            # Basic markdown processing - remove some formatting for better chunking
            import re
            
            # Remove image references
            content = re.sub(r'!\[.*?\]\(.*?\)', '', content)
            
            # Convert headers to plain text with markers
            content = re.sub(r'^#{1,6}\s+(.+)$', r'[HEADER] \1', content, flags=re.MULTILINE)
            
            # Convert links to text with URL
            content = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1 (\2)', content)
            
            return content
            
        except Exception as e:
            raise DocumentProcessingError(
                f"Markdown processing failed: {str(e)}",
                stage="markdown_processing"
            )
    
    async def _process_html(self, file_path: str) -> str:
        """Process HTML files"""
        try:
            from bs4 import BeautifulSoup
            
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            soup = BeautifulSoup(content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text content
            text = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            return text
            
        except ImportError:
            raise DocumentProcessingError(
                "BeautifulSoup library not available for HTML processing",
                stage="html_processing"
            )
        except Exception as e:
            raise DocumentProcessingError(
                f"HTML processing failed: {str(e)}",
                stage="html_processing"
            )
    
    async def _process_xml(self, file_path: str) -> str:
        """Process XML files"""
        try:
            import xml.etree.ElementTree as ET
            
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            def extract_text(element, level=0):
                """Recursively extract text from XML elements"""
                content = []
                
                # Add element text if it exists
                if element.text and element.text.strip():
                    content.append("  " * level + element.text.strip())
                
                # Process child elements
                for child in element:
                    child_content = extract_text(child, level + 1)
                    if child_content:
                        content.append(child_content)
                
                # Add tail text if it exists
                if element.tail and element.tail.strip():
                    content.append("  " * level + element.tail.strip())
                
                return "\n".join(content)
            
            return extract_text(root)
            
        except Exception as e:
            raise DocumentProcessingError(
                f"XML processing failed: {str(e)}",
                stage="xml_processing"
            )
    
    async def _process_csv(self, file_path: str) -> str:
        """Process CSV files"""
        try:
            import csv
            
            content = []
            
            with open(file_path, 'r', encoding='utf-8') as file:
                # Detect delimiter
                sample = file.read(1024)
                file.seek(0)
                
                sniffer = csv.Sniffer()
                delimiter = sniffer.sniff(sample).delimiter
                
                reader = csv.reader(file, delimiter=delimiter)
                
                # Process headers
                headers = next(reader, [])
                if headers:
                    content.append("Headers: " + " | ".join(headers))
                
                # Process data rows
                for row_num, row in enumerate(reader, 1):
                    if row:
                        row_content = " | ".join(str(cell) for cell in row)
                        content.append(f"Row {row_num}: {row_content}")
                    
                    # Limit number of rows to prevent huge documents
                    if row_num >= 1000:
                        content.append(f"... (truncated at {row_num} rows)")
                        break
            
            return "\n".join(content)
            
        except Exception as e:
            raise DocumentProcessingError(
                f"CSV processing failed: {str(e)}",
                stage="csv_processing"
            )
    
    async def _process_json(self, file_path: str) -> str:
        """Process JSON files"""
        try:
            import json
            
            with open(file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
            
            def json_to_text(obj, prefix=""):
                """Convert JSON object to readable text"""
                content = []
                
                if isinstance(obj, dict):
                    for key, value in obj.items():
                        new_prefix = f"{prefix}.{key}" if prefix else key
                        if isinstance(value, (dict, list)):
                            content.append(f"{new_prefix}:")
                            content.append(json_to_text(value, new_prefix))
                        else:
                            content.append(f"{new_prefix}: {value}")
                
                elif isinstance(obj, list):
                    for i, item in enumerate(obj):
                        new_prefix = f"{prefix}[{i}]"
                        if isinstance(item, (dict, list)):
                            content.append(f"{new_prefix}:")
                            content.append(json_to_text(item, new_prefix))
                        else:
                            content.append(f"{new_prefix}: {item}")
                
                else:
                    content.append(str(obj))
                
                return "\n".join(content)
            
            return json_to_text(data)
            
        except Exception as e:
            raise DocumentProcessingError(
                f"JSON processing failed: {str(e)}",
                stage="json_processing"
            )
    
    async def _create_chunks(self, content: str, metadata: Dict[str, Any]) -> List[DocumentChunk]:
        """Create chunks from content using the specified strategy"""
        
        if self.chunking_strategy == ChunkingStrategy.FIXED_SIZE:
            return await self._create_fixed_size_chunks(content, metadata)
        elif self.chunking_strategy == ChunkingStrategy.SENTENCE:
            return await self._create_sentence_chunks(content, metadata)
        elif self.chunking_strategy == ChunkingStrategy.PARAGRAPH:
            return await self._create_paragraph_chunks(content, metadata)
        elif self.chunking_strategy == ChunkingStrategy.SEMANTIC:
            return await self._create_semantic_chunks(content, metadata)
        elif self.chunking_strategy == ChunkingStrategy.RECURSIVE:
            return await self._create_recursive_chunks(content, metadata)
        else:
            # Default to fixed size
            return await self._create_fixed_size_chunks(content, metadata)
    
    async def _create_fixed_size_chunks(self, content: str, metadata: Dict[str, Any]) -> List[DocumentChunk]:
        """Create fixed-size chunks with overlap"""
        
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(content):
            end = start + self.chunk_size
            
            # If not the last chunk, try to end at word boundary
            if end < len(content):
                # Look for space within the overlap region
                boundary_search_start = max(start + self.chunk_size - self.chunk_overlap, start)
                boundary = content.rfind(' ', boundary_search_start, end)
                
                if boundary > start:
                    end = boundary
            
            chunk_content = content[start:end].strip()
            
            if chunk_content:
                chunk = DocumentChunk(
                    id=str(uuid.uuid4()),
                    document_id=metadata["document_id"],
                    content=chunk_content,
                    metadata={
                        **metadata,
                        "start_position": start,
                        "end_position": end,
                        "chunk_length": len(chunk_content)
                    },
                    chunk_index=chunk_index,
                    start_position=start,
                    end_position=end
                )
                
                chunks.append(chunk)
                chunk_index += 1
            
            # Move start position for next chunk
            start = max(start + self.chunk_size - self.chunk_overlap, start + 1)
        
        return chunks
    
    async def _create_sentence_chunks(self, content: str, metadata: Dict[str, Any]) -> List[DocumentChunk]:
        """Create chunks based on sentence boundaries"""
        
        import re
        
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+\s+', content)
        
        chunks = []
        current_chunk = ""
        chunk_index = 0
        start_position = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Check if adding this sentence would exceed chunk size
            if current_chunk and len(current_chunk) + len(sentence) + 1 > self.chunk_size:
                # Create chunk with current content
                if current_chunk.strip():
                    chunk = DocumentChunk(
                        id=str(uuid.uuid4()),
                        document_id=metadata["document_id"],
                        content=current_chunk.strip(),
                        metadata={
                            **metadata,
                            "start_position": start_position,
                            "end_position": start_position + len(current_chunk),
                            "sentence_count": len(re.split(r'[.!?]+', current_chunk))
                        },
                        chunk_index=chunk_index,
                        start_position=start_position,
                        end_position=start_position + len(current_chunk)
                    )
                    
                    chunks.append(chunk)
                    chunk_index += 1
                    start_position += len(current_chunk)
                
                current_chunk = sentence
            else:
                if current_chunk:
                    current_chunk += " " + sentence
                else:
                    current_chunk = sentence
        
        # Add final chunk
        if current_chunk.strip():
            chunk = DocumentChunk(
                id=str(uuid.uuid4()),
                document_id=metadata["document_id"],
                content=current_chunk.strip(),
                metadata={
                    **metadata,
                    "start_position": start_position,
                    "end_position": start_position + len(current_chunk),
                    "sentence_count": len(re.split(r'[.!?]+', current_chunk))
                },
                chunk_index=chunk_index,
                start_position=start_position,
                end_position=start_position + len(current_chunk)
            )
            
            chunks.append(chunk)
        
        return chunks
    
    async def _create_paragraph_chunks(self, content: str, metadata: Dict[str, Any]) -> List[DocumentChunk]:
        """Create chunks based on paragraph boundaries"""
        
        paragraphs = content.split('\n\n')
        
        chunks = []
        current_chunk = ""
        chunk_index = 0
        start_position = 0
        
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            
            # Check if adding this paragraph would exceed chunk size
            if current_chunk and len(current_chunk) + len(paragraph) + 2 > self.chunk_size:
                # Create chunk with current content
                if current_chunk.strip():
                    chunk = DocumentChunk(
                        id=str(uuid.uuid4()),
                        document_id=metadata["document_id"],
                        content=current_chunk.strip(),
                        metadata={
                            **metadata,
                            "start_position": start_position,
                            "end_position": start_position + len(current_chunk),
                            "paragraph_count": len(current_chunk.split('\n\n'))
                        },
                        chunk_index=chunk_index,
                        start_position=start_position,
                        end_position=start_position + len(current_chunk)
                    )
                    
                    chunks.append(chunk)
                    chunk_index += 1
                    start_position += len(current_chunk)
                
                current_chunk = paragraph
            else:
                if current_chunk:
                    current_chunk += "\n\n" + paragraph
                else:
                    current_chunk = paragraph
        
        # Add final chunk
        if current_chunk.strip():
            chunk = DocumentChunk(
                id=str(uuid.uuid4()),
                document_id=metadata["document_id"],
                content=current_chunk.strip(),
                metadata={
                    **metadata,
                    "start_position": start_position,
                    "end_position": start_position + len(current_chunk),
                    "paragraph_count": len(current_chunk.split('\n\n'))
                },
                chunk_index=chunk_index,
                start_position=start_position,
                end_position=start_position + len(current_chunk)
            )
            
            chunks.append(chunk)
        
        return chunks
    
    async def _create_semantic_chunks(self, content: str, metadata: Dict[str, Any]) -> List[DocumentChunk]:
        """Create semantically coherent chunks (simplified implementation)"""
        
        # For now, use sentence-based chunking as a proxy for semantic chunking
        # In a more advanced implementation, you would use NLP models to identify
        # semantic boundaries
        
        return await self._create_sentence_chunks(content, metadata)
    
    async def _create_recursive_chunks(self, content: str, metadata: Dict[str, Any]) -> List[DocumentChunk]:
        """Create chunks using recursive splitting strategy"""
        
        # Recursive splitting: try paragraph, then sentence, then fixed size
        
        # First, try paragraph-based splitting
        paragraphs = content.split('\n\n')
        
        chunks = []
        chunk_index = 0
        
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
                
            if len(paragraph) <= self.chunk_size:
                # Paragraph fits in one chunk
                chunk = DocumentChunk(
                    id=str(uuid.uuid4()),
                    document_id=metadata["document_id"],
                    content=paragraph,
                    metadata={
                        **metadata,
                        "chunk_type": "paragraph",
                        "chunk_length": len(paragraph)
                    },
                    chunk_index=chunk_index
                )
                
                chunks.append(chunk)
                chunk_index += 1
                
            else:
                # Paragraph too large, split by sentences
                import re
                sentences = re.split(r'[.!?]+\s+', paragraph)
                
                current_chunk = ""
                
                for sentence in sentences:
                    sentence = sentence.strip()
                    if not sentence:
                        continue
                    
                    if len(current_chunk) + len(sentence) + 1 <= self.chunk_size:
                        if current_chunk:
                            current_chunk += " " + sentence
                        else:
                            current_chunk = sentence
                    else:
                        # Create chunk with current content
                        if current_chunk.strip():
                            chunk = DocumentChunk(
                                id=str(uuid.uuid4()),
                                document_id=metadata["document_id"],
                                content=current_chunk.strip(),
                                metadata={
                                    **metadata,
                                    "chunk_type": "sentence_group",
                                    "chunk_length": len(current_chunk)
                                },
                                chunk_index=chunk_index
                            )
                            
                            chunks.append(chunk)
                            chunk_index += 1
                        
                        # If sentence itself is too large, split it
                        if len(sentence) > self.chunk_size:
                            sentence_chunks = await self._create_fixed_size_chunks(
                                sentence, 
                                {**metadata, "chunk_type": "fixed_size_from_sentence"}
                            )
                            
                            for sc in sentence_chunks:
                                sc.chunk_index = chunk_index
                                chunks.append(sc)
                                chunk_index += 1
                            
                            current_chunk = ""
                        else:
                            current_chunk = sentence
                
                # Add final sentence chunk
                if current_chunk.strip():
                    chunk = DocumentChunk(
                        id=str(uuid.uuid4()),
                        document_id=metadata["document_id"],
                        content=current_chunk.strip(),
                        metadata={
                            **metadata,
                            "chunk_type": "sentence_group",
                            "chunk_length": len(current_chunk)
                        },
                        chunk_index=chunk_index
                    )
                    
                    chunks.append(chunk)
                    chunk_index += 1
        
        return chunks
    
    def calculate_content_hash(self, content: str) -> str:
        """Calculate SHA-256 hash of content"""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    async def estimate_processing_time(self, file_path: str) -> float:
        """Estimate processing time based on file size and type"""
        
        try:
            file_size = Path(file_path).stat().st_size
            file_type = self._detect_file_type(file_path)
            
            # Base processing rates (MB per second) for different file types
            processing_rates = {
                FileType.TXT: 10.0,
                FileType.MD: 8.0,
                FileType.CSV: 5.0,
                FileType.JSON: 6.0,
                FileType.HTML: 4.0,
                FileType.XML: 4.0,
                FileType.PDF: 2.0,
                FileType.DOCX: 3.0,
            }
            
            rate = processing_rates.get(file_type, 2.0)  # Default to 2 MB/s
            file_size_mb = file_size / (1024 * 1024)
            
            estimated_time = file_size_mb / rate
            
            # Add overhead for chunking and embedding
            if self.embedding_service:
                estimated_time *= 2  # Double time if embeddings are needed
            
            return max(estimated_time, 1.0)  # Minimum 1 second
            
        except Exception:
            return 30.0  # Default estimate
