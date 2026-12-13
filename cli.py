#!/usr/bin/env python3
"""
RAG LLM Template v2.0 - Command Line Interface
Administrative and management tool for multi-provider RAG application
"""

import asyncio
import click
import json
import sys
import os
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime
import time

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from app.dependencies import get_container, get_system_info, validate_configuration
    from app.logger import logger
    from config import settings
except ImportError as e:
    print(f"❌ Failed to import application modules: {e}")
    print("Make sure you're running this from the application root directory")
    sys.exit(1)


class Colors:
    """ANSI color codes for terminal output"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def print_header(text: str):
    """Print a formatted header"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(60)}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}\n")


def print_success(text: str):
    """Print success message"""
    print(f"{Colors.OKGREEN}✅ {text}{Colors.ENDC}")


def print_warning(text: str):
    """Print warning message"""
    print(f"{Colors.WARNING}⚠️  {text}{Colors.ENDC}")


def print_error(text: str):
    """Print error message"""
    print(f"{Colors.FAIL}❌ {text}{Colors.ENDC}")


def print_info(text: str):
    """Print info message"""
    print(f"{Colors.OKCYAN}ℹ️  {text}{Colors.ENDC}")


@click.group()
@click.version_option(version="2.0.0", prog_name="RAG LLM Template CLI")
def cli():
    """
    RAG LLM Template v2.0 - Command Line Interface
    
    Administrative and management tool for multi-provider RAG application.
    """
    pass


# =============================================================================
# System Commands
# =============================================================================

@cli.group()
def system():
    """System management commands"""
    pass


@system.command()
def info():
    """Show system information"""
    print_header("SYSTEM INFORMATION")
    
    try:
        loop = asyncio.get_event_loop()
        system_info = loop.run_until_complete(get_system_info())
        
        # Basic info
        print(f"{Colors.BOLD}Configuration:{Colors.ENDC}")
        config = system_info['configuration']
        print(f"  • LLM Provider: {Colors.OKGREEN}{config['llm_provider']}{Colors.ENDC}")
        print(f"  • Embedding Provider: {Colors.OKGREEN}{config['embedding_provider']}{Colors.ENDC}")
        print(f"  • Vector Store: {Colors.OKGREEN}{config['vector_store_type']}{Colors.ENDC}")
        print(f"  • Database: {Colors.OKGREEN}{config['database_type']}{Colors.ENDC}")
        
        # Available providers
        print(f"\n{Colors.BOLD}Available Providers:{Colors.ENDC}")
        providers = system_info['available_providers']
        for provider_type, provider_list in providers.items():
            print(f"  • {provider_type.title()}: {', '.join(provider_list)}")
        
        # Health status
        print(f"\n{Colors.BOLD}Health Status:{Colors.ENDC}")
        health = system_info['health']
        overall_status = Colors.OKGREEN + "Healthy" + Colors.ENDC if health['overall'] else Colors.FAIL + "Unhealthy" + Colors.ENDC
        print(f"  • Overall: {overall_status}")
        
        for component in health['components']:
            status = Colors.OKGREEN + "✓" + Colors.ENDC if component['status'] else Colors.FAIL + "✗" + Colors.ENDC
            print(f"  • {component['component'].title()}: {status}")
        
        print_success("System information retrieved successfully")
        
    except Exception as e:
        print_error(f"Failed to get system information: {str(e)}")
        sys.exit(1)


@system.command()
def health():
    """Check system health"""
    print_header("HEALTH CHECK")
    
    try:
        container = get_container()
        loop = asyncio.get_event_loop()
        health_status = loop.run_until_complete(container.health_check())
        
        overall_healthy = health_status.get('overall', False)
        
        if overall_healthy:
            print_success("System is healthy")
        else:
            print_error("System has health issues")
        
        print(f"\n{Colors.BOLD}Component Status:{Colors.ENDC}")
        for component, status in health_status.items():
            if component == 'overall':
                continue
                
            if isinstance(status, bool):
                status_text = Colors.OKGREEN + "Healthy" + Colors.ENDC if status else Colors.FAIL + "Unhealthy" + Colors.ENDC
                print(f"  • {component.title()}: {status_text}")
            
            # Show error if available
            error_key = f"{component}_error"
            if error_key in health_status and health_status[error_key]:
                print(f"    Error: {health_status[error_key]}")
        
        sys.exit(0 if overall_healthy else 1)
        
    except Exception as e:
        print_error(f"Health check failed: {str(e)}")
        sys.exit(1)


@system.command()
def validate():
    """Validate system configuration"""
    print_header("CONFIGURATION VALIDATION")
    
    try:
        errors = validate_configuration()
        
        if not errors:
            print_success("Configuration is valid")
            print(f"\n{Colors.BOLD}Current Configuration:{Colors.ENDC}")
            print(f"  • LLM Provider: {settings.llm_provider}")
            print(f"  • Embedding Provider: {settings.embedding_provider}")
            print(f"  • Vector Store: {settings.vector_store_type}")
            print(f"  • Database: {settings.database_type}")
        else:
            print_error("Configuration validation failed")
            print(f"\n{Colors.BOLD}Errors:{Colors.ENDC}")
            for error in errors:
                print(f"  • {error}")
            sys.exit(1)
        
    except Exception as e:
        print_error(f"Validation failed: {str(e)}")
        sys.exit(1)


# =============================================================================
# Database Commands
# =============================================================================

@cli.group()
def database():
    """Database management commands"""
    pass


@database.command()
def init():
    """Initialize database"""
    print_header("DATABASE INITIALIZATION")
    
    try:
        container = get_container()
        loop = asyncio.get_event_loop()
        loop.run_until_complete(container.init_resources())
        print_success("Database initialized successfully")
        
    except Exception as e:
        print_error(f"Database initialization failed: {str(e)}")
        sys.exit(1)


@database.command()
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
def reset(confirm):
    """Reset database (WARNING: This will delete all data)"""
    print_header("DATABASE RESET")
    
    if not confirm:
        print_warning("This will delete ALL data in the database!")
        if not click.confirm("Are you sure you want to continue?"):
            print_info("Database reset cancelled")
            return
    
    try:
        container = get_container()
        loop = asyncio.get_event_loop()
        
        # Get database adapter and reset
        db_adapter = container.database_adapter()
        loop.run_until_complete(db_adapter.initialize())
        loop.run_until_complete(db_adapter.create_tables())
        
        print_success("Database reset completed")
        
    except Exception as e:
        print_error(f"Database reset failed: {str(e)}")
        sys.exit(1)


# =============================================================================
# Provider Commands
# =============================================================================

@cli.group()
def providers():
    """Provider management commands"""
    pass


@providers.command()
def list():
    """List all available providers"""
    print_header("AVAILABLE PROVIDERS")
    
    try:
        loop = asyncio.get_event_loop()
        system_info = loop.run_until_complete(get_system_info())
        
        providers = system_info['available_providers']
        
        for provider_type, provider_list in providers.items():
            print(f"{Colors.BOLD}{provider_type.title()} Providers:{Colors.ENDC}")
            for provider in provider_list:
                # Highlight current provider
                if provider == getattr(settings, f"{provider_type}_provider", None):
                    print(f"  • {Colors.OKGREEN}{provider}{Colors.ENDC} (current)")
                else:
                    print(f"  • {provider}")
            print()
        
    except Exception as e:
        print_error(f"Failed to list providers: {str(e)}")
        sys.exit(1)


@providers.command()
def test():
    """Test all configured providers"""
    print_header("PROVIDER TESTING")
    
    try:
        container = get_container()
        loop = asyncio.get_event_loop()
        
        # Test LLM
        print(f"{Colors.BOLD}Testing LLM Provider ({settings.llm_provider}):{Colors.ENDC}")
        try:
            llm_service = container.llm_service()
            start_time = time.time()
            response = loop.run_until_complete(
                llm_service.generate_response([
                    {"role": "user", "content": "Hello, this is a test. Please respond briefly."}
                ])
            )
            response_time = time.time() - start_time
            print_success(f"LLM test passed ({response_time:.2f}s)")
            print(f"  Response: {response[:100]}...")
        except Exception as e:
            print_error(f"LLM test failed: {str(e)}")
        
        # Test Embedding
        print(f"\n{Colors.BOLD}Testing Embedding Provider ({settings.embedding_provider}):{Colors.ENDC}")
        try:
            embedding_service = container.embedding_service()
            start_time = time.time()
            embedding = loop.run_until_complete(
                embedding_service.embed_text("This is a test text for embedding.")
            )
            response_time = time.time() - start_time
            print_success(f"Embedding test passed ({response_time:.2f}s)")
            print(f"  Dimension: {len(embedding)}")
        except Exception as e:
            print_error(f"Embedding test failed: {str(e)}")
        
        # Test Vector Store
        print(f"\n{Colors.BOLD}Testing Vector Store ({settings.vector_store_type}):{Colors.ENDC}")
        try:
            vector_store = container.vector_store()
            start_time = time.time()
            stats = loop.run_until_complete(vector_store.get_collection_stats())
            response_time = time.time() - start_time
            print_success(f"Vector store test passed ({response_time:.2f}s)")
            print(f"  Documents: {stats.get('document_count', 'Unknown')}")
        except Exception as e:
            print_error(f"Vector store test failed: {str(e)}")
        
        # Test Database
        print(f"\n{Colors.BOLD}Testing Database ({settings.database_type}):{Colors.ENDC}")
        try:
            db_adapter = container.database_adapter()
            start_time = time.time()
            health = loop.run_until_complete(db_adapter.health_check())
            response_time = time.time() - start_time
            if health:
                print_success(f"Database test passed ({response_time:.2f}s)")
            else:
                print_error("Database test failed")
        except Exception as e:
            print_error(f"Database test failed: {str(e)}")
        
    except Exception as e:
        print_error(f"Provider testing failed: {str(e)}")
        sys.exit(1)


# =============================================================================
# Document Commands
# =============================================================================

@cli.group()
def documents():
    """Document management commands"""
    pass


@documents.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--title', help='Document title')
@click.option('--description', help='Document description')
def upload(file_path, title, description):
    """Upload and process a document"""
    print_header("DOCUMENT UPLOAD")
    
    try:
        from app.ingestion.document_processor import DocumentProcessor
        
        container = get_container()
        
        # Initialize processor
        processor = DocumentProcessor(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            embedding_service=container.embedding_service()
        )
        
        # Generate document ID
        import uuid
        document_id = str(uuid.uuid4())
        
        print_info(f"Processing document: {file_path}")
        print_info(f"Document ID: {document_id}")
        
        # Process document
        loop = asyncio.get_event_loop()
        content, chunks = loop.run_until_complete(
            processor.process_document(
                file_path=file_path,
                document_id=document_id,
                user_id=1,  # Default user ID for CLI
                metadata={
                    "title": title or Path(file_path).stem,
                    "description": description or "",
                    "uploaded_via": "cli"
                }
            )
        )
        
        print_success(f"Document processed successfully")
        print(f"  • Content length: {len(content)} characters")
        print(f"  • Chunks created: {len(chunks)}")
        
        # Add to vector store
        vector_store = container.vector_store()
        if chunks:
            documents_list = [chunk.content for chunk in chunks]
            metadatas = [chunk.metadata for chunk in chunks]
            ids = [chunk.id for chunk in chunks]
            
            loop.run_until_complete(
                vector_store.add_documents(
                    documents=documents_list,
                    metadatas=metadatas,
                    ids=ids
                )
            )
            
            print_success(f"Added {len(chunks)} chunks to vector store")
        
    except Exception as e:
        print_error(f"Document upload failed: {str(e)}")
        sys.exit(1)


@documents.command()
def stats():
    """Show document statistics"""
    print_header("DOCUMENT STATISTICS")
    
    try:
        container = get_container()
        loop = asyncio.get_event_loop()
        
        # Get vector store stats
        vector_store = container.vector_store()
        stats = loop.run_until_complete(vector_store.get_collection_stats())
        
        print(f"{Colors.BOLD}Vector Store Statistics:{Colors.ENDC}")
        print(f"  • Collection: {stats.get('collection_name', 'Unknown')}")
        print(f"  • Documents: {stats.get('document_count', 0)}")
        print(f"  • Embedding Dimension: {stats.get('embedding_dimension', 'Unknown')}")
        
        print_success("Document statistics retrieved")
        
    except Exception as e:
        print_error(f"Failed to get document statistics: {str(e)}")
        sys.exit(1)


# =============================================================================
# Chat Commands
# =============================================================================

@cli.group()
def chat():
    """Chat and conversation commands"""
    pass


@chat.command()
@click.argument('message')
@click.option('--use-rag', is_flag=True, default=True, help='Use RAG for response')
@click.option('--max-chunks', type=int, default=5, help='Maximum chunks to retrieve')
def ask(message, use_rag, max_chunks):
    """Ask a question to the RAG system"""
    print_header("CHAT QUERY")
    
    try:
        container = get_container()
        
        # Initialize chat service
        chat_service = container.chat_service()
        
        print_info(f"Query: {message}")
        print_info(f"RAG enabled: {use_rag}")
        
        # Create chat request
        from app.schema import ChatRequest
        request = ChatRequest(
            message=message,
            use_rag=use_rag,
            max_chunks=max_chunks
        )
        
        # Process request
        loop = asyncio.get_event_loop()
        start_time = time.time()
        response = loop.run_until_complete(
            chat_service.process_chat_request(request, user_id=1)
        )
        response_time = time.time() - start_time
        
        print(f"\n{Colors.BOLD}Response:{Colors.ENDC}")
        print(f"{response.message}")
        
        print(f"\n{Colors.BOLD}Metadata:{Colors.ENDC}")
        print(f"  • Response Time: {response_time:.2f}s")
        print(f"  • Model Used: {response.llm_provider}")
        print(f"  • Chunks Retrieved: {response.chunks_retrieved}")
        print(f"  • Tokens Used: {response.tokens_used}")
        
        if response.sources:
            print(f"\n{Colors.BOLD}Sources:{Colors.ENDC}")
            for i, source in enumerate(response.sources, 1):
                print(f"  {i}. Score: {source.score:.3f}")
                print(f"     Content: {source.content[:100]}...")
        
        print_success("Query processed successfully")
        
    except Exception as e:
        print_error(f"Chat query failed: {str(e)}")
        sys.exit(1)


# =============================================================================
# Utility Commands
# =============================================================================

@cli.group()
def utils():
    """Utility commands"""
    pass


@utils.command()
@click.argument('output_file', type=click.Path())
def export_config(output_file):
    """Export current configuration to file"""
    print_header("CONFIGURATION EXPORT")
    
    try:
        config_data = {
            "llm_provider": settings.llm_provider,
            "embedding_provider": settings.embedding_provider,
            "vector_store_type": settings.vector_store_type,
            "database_type": settings.database_type,
            "chunk_size": settings.chunk_size,
            "chunk_overlap": settings.chunk_overlap,
            "max_chunks_returned": settings.max_chunks_returned,
            "similarity_threshold": settings.similarity_threshold,
            "exported_at": datetime.utcnow().isoformat()
        }
        
        with open(output_file, 'w') as f:
            json.dump(config_data, f, indent=2)
        
        print_success(f"Configuration exported to {output_file}")
        
    except Exception as e:
        print_error(f"Configuration export failed: {str(e)}")
        sys.exit(1)


@utils.command()
def benchmark():
    """Run performance benchmarks"""
    print_header("PERFORMANCE BENCHMARK")
    
    try:
        container = get_container()
        loop = asyncio.get_event_loop()
        
        # Test embedding performance
        print(f"{Colors.BOLD}Embedding Benchmark:{Colors.ENDC}")
        embedding_service = container.embedding_service()
        
        test_texts = [
            "This is a test sentence for embedding benchmark.",
            "Another test sentence with different content.",
            "A third sentence to test embedding performance.",
            "Performance testing requires multiple samples.",
            "This benchmark measures embedding speed."
        ]
        
        start_time = time.time()
        embeddings = loop.run_until_complete(
            embedding_service.embed_texts(test_texts)
        )
        embed_time = time.time() - start_time
        
        print(f"  • Texts: {len(test_texts)}")
        print(f"  • Total Time: {embed_time:.3f}s")
        print(f"  • Time per Text: {embed_time/len(test_texts):.3f}s")
        print(f"  • Dimension: {len(embeddings[0])}")
        
        # Test LLM performance
        print(f"\n{Colors.BOLD}LLM Benchmark:{Colors.ENDC}")
        llm_service = container.llm_service()
        
        start_time = time.time()
        response = loop.run_until_complete(
            llm_service.generate_response([
                {"role": "user", "content": "Write a brief paragraph about artificial intelligence."}
            ])
        )
        llm_time = time.time() - start_time
        
        print(f"  • Response Time: {llm_time:.3f}s")
        print(f"  • Response Length: {len(response)} characters")
        print(f"  • Characters per Second: {len(response)/llm_time:.1f}")
        
        print_success("Benchmark completed")
        
    except Exception as e:
        print_error(f"Benchmark failed: {str(e)}")
        sys.exit(1)


@utils.command()
def logs():
    """Show recent application logs"""
    print_header("APPLICATION LOGS")
    
    try:
        log_file = Path("logs/rag_llm_template.log")
        
        if not log_file.exists():
            print_warning("Log file not found")
            return
        
        # Read last 50 lines
        with open(log_file, 'r') as f:
            lines = f.readlines()
            recent_lines = lines[-50:] if len(lines) > 50 else lines
        
        print(f"{Colors.BOLD}Recent Log Entries:{Colors.ENDC}")
        for line in recent_lines:
            line = line.strip()
            if "ERROR" in line:
                print(f"{Colors.FAIL}{line}{Colors.ENDC}")
            elif "WARNING" in line:
                print(f"{Colors.WARNING}{line}{Colors.ENDC}")
            elif "INFO" in line:
                print(f"{Colors.OKCYAN}{line}{Colors.ENDC}")
            else:
                print(line)
        
        print_success(f"Showing {len(recent_lines)} recent log entries")
        
    except Exception as e:
        print_error(f"Failed to read logs: {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    try:
        cli()
    except KeyboardInterrupt:
        print_info("\nOperation cancelled by user")
        sys.exit(0)
    except Exception as e:
        print_error(f"Unexpected error: {str(e)}")
        sys.exit(1)
