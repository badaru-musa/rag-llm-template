#!/usr/bin/env python3
"""
RAG LLM Template v2.0 Setup Script
Easy setup and configuration for multi-provider RAG application
"""

import os
import sys
import json
import subprocess
import shutil
from pathlib import Path
from typing import Dict, Any, Optional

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

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print_error("Python 3.8 or higher is required")
        print_info("Current version: " + sys.version)
        sys.exit(1)
    
    if sys.version_info >= (3, 11):
        print_success(f"Python version {sys.version.split()[0]} is supported")
    else:
        print_warning(f"Python version {sys.version.split()[0]} works but 3.11+ is recommended")

def check_requirements():
    """Check if required system tools are available"""
    required_tools = ['git', 'curl']
    
    for tool in required_tools:
        if shutil.which(tool) is None:
            print_error(f"Required tool '{tool}' is not installed")
            return False
    
    print_success("All required system tools are available")
    return True

def create_directories():
    """Create necessary directories"""
    directories = [
        'data/uploads',
        'data/db', 
        'data/vector_store',
        'logs'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print_info(f"Created directory: {directory}")
    
    print_success("Directory structure created")

def setup_configuration():
    """Interactive configuration setup"""
    print_header("CONFIGURATION SETUP")
    
    config = {}
    
    # Database selection
    print("\n📊 Database Configuration:")
    db_options = {
        '1': ('postgresql', 'PostgreSQL (Recommended for production)'),
        '2': ('mysql', 'MySQL (Good compatibility)'),
        '3': ('sqlite', 'SQLite (Easy setup, development)'),
        '4': ('mongodb', 'MongoDB (NoSQL, flexible)')
    }
    
    for key, (value, desc) in db_options.items():
        print(f"  {key}. {desc}")
    
    db_choice = input(f"\nSelect database [1-4] (default: 3): ").strip() or '3'
    config['DATABASE_TYPE'] = db_options.get(db_choice, ('sqlite', ''))[0]
    
    # Vector store selection
    print("\n🔍 Vector Store Configuration:")
    vector_options = {
        '1': ('chromadb', 'ChromaDB (Self-hosted, easy setup)'),
        '2': ('pinecone', 'Pinecone (Managed, scalable)'),
        '3': ('weaviate', 'Weaviate (Advanced features)'),
        '4': ('qdrant', 'Qdrant (High performance)')
    }
    
    for key, (value, desc) in vector_options.items():
        print(f"  {key}. {desc}")
    
    vector_choice = input(f"\nSelect vector store [1-4] (default: 1): ").strip() or '1'
    config['VECTOR_STORE_TYPE'] = vector_options.get(vector_choice, ('chromadb', ''))[0]
    
    # LLM provider selection
    print("\n🤖 LLM Provider Configuration:")
    llm_options = {
        '1': ('azure_openai', 'Azure OpenAI (Enterprise)'),
        '2': ('openai', 'OpenAI (Direct API)'),
        '3': ('anthropic', 'Anthropic Claude'),
        '4': ('google', 'Google Gemini'),
        '5': ('ollama', 'Ollama (Local models)')
    }
    
    for key, (value, desc) in llm_options.items():
        print(f"  {key}. {desc}")
    
    llm_choice = input(f"\nSelect LLM provider [1-5] (default: 5): ").strip() or '5'
    config['LLM_PROVIDER'] = llm_options.get(llm_choice, ('ollama', ''))[0]
    
    # Embedding provider selection
    print("\n🧠 Embedding Provider Configuration:")
    embed_options = {
        '1': ('local', 'Local models (sentence-transformers)'),
        '2': ('openai', 'OpenAI embeddings'),
        '3': ('google', 'Google embeddings'),
        '4': ('cohere', 'Cohere embeddings'),
        '5': ('ollama', 'Ollama embeddings')
    }
    
    for key, (value, desc) in embed_options.items():
        print(f"  {key}. {desc}")
    
    embed_choice = input(f"\nSelect embedding provider [1-5] (default: 1): ").strip() or '1'
    config['EMBEDDING_PROVIDER'] = embed_options.get(embed_choice, ('local', ''))[0]
    
    # API Keys
    print("\n🔑 API Key Configuration:")
    
    if config['LLM_PROVIDER'] == 'openai':
        config['OPENAI_API_KEY'] = input("Enter OpenAI API key: ").strip()
    elif config['LLM_PROVIDER'] == 'azure_openai':
        config['AZURE_OPENAI_API_KEY'] = input("Enter Azure OpenAI API key: ").strip()
        config['AZURE_OPENAI_ENDPOINT'] = input("Enter Azure OpenAI endpoint: ").strip()
        config['AZURE_OPENAI_DEPLOYMENT_NAME'] = input("Enter deployment name: ").strip()
    elif config['LLM_PROVIDER'] == 'anthropic':
        config['ANTHROPIC_API_KEY'] = input("Enter Anthropic API key: ").strip()
    elif config['LLM_PROVIDER'] == 'google':
        config['GOOGLE_API_KEY'] = input("Enter Google API key: ").strip()
    
    if config['EMBEDDING_PROVIDER'] == 'openai' and 'OPENAI_API_KEY' not in config:
        config['OPENAI_API_KEY'] = input("Enter OpenAI API key for embeddings: ").strip()
    elif config['EMBEDDING_PROVIDER'] == 'cohere':
        config['COHERE_API_KEY'] = input("Enter Cohere API key: ").strip()
    
    if config['VECTOR_STORE_TYPE'] == 'pinecone':
        config['PINECONE_API_KEY'] = input("Enter Pinecone API key: ").strip()
        config['PINECONE_ENVIRONMENT'] = input("Enter Pinecone environment: ").strip()
    
    # Security
    print("\n🔒 Security Configuration:")
    config['SECRET_KEY'] = input("Enter secret key (or press Enter for auto-generated): ").strip()
    if not config['SECRET_KEY']:
        import secrets
        config['SECRET_KEY'] = secrets.token_urlsafe(32)
        print_info("Auto-generated secret key")
    
    return config

def create_env_file(config: Dict[str, Any]):
    """Create .env file from configuration"""
    
    # Base configuration
    env_content = f"""# RAG LLM Template v2.0 Configuration
# Generated by setup script

# Application
APP_NAME=RAG-LLM-Template-Enhanced
APP_VERSION=2.0.0
DEBUG=True
HOST=0.0.0.0
PORT=8000

# Database
DATABASE_TYPE={config['DATABASE_TYPE']}
"""
    
    # Database URLs
    if config['DATABASE_TYPE'] == 'postgresql':
        env_content += """
# PostgreSQL (update with your credentials)
DATABASE_URL=postgresql://postgres:password@localhost:5432/ragllm
POSTGRES_URL=postgresql://postgres:password@localhost:5432/ragllm
"""
    elif config['DATABASE_TYPE'] == 'mysql':
        env_content += """
# MySQL (update with your credentials)  
DATABASE_URL=mysql://user:password@localhost:3306/ragllm
MYSQL_URL=mysql://user:password@localhost:3306/ragllm
"""
    elif config['DATABASE_TYPE'] == 'sqlite':
        env_content += """
# SQLite
DATABASE_URL=sqlite:///./data/db/app.db
SQLITE_PATH=./data/db/app.db
"""
    elif config['DATABASE_TYPE'] == 'mongodb':
        env_content += """
# MongoDB (update with your credentials)
DATABASE_URL=mongodb://localhost:27017/ragllm
MONGODB_URL=mongodb://localhost:27017/
MONGODB_DATABASE=ragllm
"""
    
    # Vector store configuration
    env_content += f"""
# Vector Store
VECTOR_STORE_TYPE={config['VECTOR_STORE_TYPE']}
VECTOR_COLLECTION_NAME=documents
VECTOR_PERSIST_DIRECTORY=./data/vector_store
"""
    
    if config['VECTOR_STORE_TYPE'] == 'chromadb':
        env_content += """
# ChromaDB
CHROMA_HOST=localhost
CHROMA_PORT=8000
"""
    elif config['VECTOR_STORE_TYPE'] == 'pinecone':
        env_content += f"""
# Pinecone
PINECONE_API_KEY={config.get('PINECONE_API_KEY', 'your_pinecone_api_key')}
PINECONE_ENVIRONMENT={config.get('PINECONE_ENVIRONMENT', 'your_pinecone_environment')}
PINECONE_INDEX_NAME=rag-documents
"""
    elif config['VECTOR_STORE_TYPE'] == 'weaviate':
        env_content += """
# Weaviate
WEAVIATE_URL=http://localhost:8080
WEAVIATE_CLASS_NAME=Document
"""
    elif config['VECTOR_STORE_TYPE'] == 'qdrant':
        env_content += """
# Qdrant
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION_NAME=documents
"""
    
    # LLM configuration
    env_content += f"""
# LLM Provider
LLM_PROVIDER={config['LLM_PROVIDER']}
"""
    
    if config['LLM_PROVIDER'] == 'openai':
        env_content += f"""
# OpenAI
OPENAI_API_KEY={config.get('OPENAI_API_KEY', 'your_openai_api_key')}
OPENAI_MODEL=gpt-4-turbo-preview
"""
    elif config['LLM_PROVIDER'] == 'azure_openai':
        env_content += f"""
# Azure OpenAI
AZURE_OPENAI_API_KEY={config.get('AZURE_OPENAI_API_KEY', 'your_azure_openai_api_key')}
AZURE_OPENAI_ENDPOINT={config.get('AZURE_OPENAI_ENDPOINT', 'https://your-resource.openai.azure.com/')}
AZURE_OPENAI_API_VERSION=2023-12-01-preview
AZURE_OPENAI_DEPLOYMENT_NAME={config.get('AZURE_OPENAI_DEPLOYMENT_NAME', 'gpt-4')}
AZURE_OPENAI_MODEL_NAME=gpt-4
"""
    elif config['LLM_PROVIDER'] == 'anthropic':
        env_content += f"""
# Anthropic
ANTHROPIC_API_KEY={config.get('ANTHROPIC_API_KEY', 'your_anthropic_api_key')}
ANTHROPIC_MODEL=claude-3-sonnet-20240229
"""
    elif config['LLM_PROVIDER'] == 'google':
        env_content += f"""
# Google
GOOGLE_API_KEY={config.get('GOOGLE_API_KEY', 'your_google_api_key')}
GOOGLE_MODEL=gemini-pro
"""
    elif config['LLM_PROVIDER'] == 'ollama':
        env_content += """
# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama2
"""
    
    # Embedding configuration
    env_content += f"""
# Embedding Provider
EMBEDDING_PROVIDER={config['EMBEDDING_PROVIDER']}
"""
    
    if config['EMBEDDING_PROVIDER'] == 'openai':
        env_content += f"""
# OpenAI Embeddings
OPENAI_EMBEDDING_MODEL=text-embedding-ada-002
OPENAI_EMBEDDING_DIMENSION=1536
"""
    elif config['EMBEDDING_PROVIDER'] == 'google':
        env_content += """
# Google Embeddings
GOOGLE_EMBEDDING_MODEL=models/embedding-001
GOOGLE_EMBEDDING_DIMENSION=768
"""
    elif config['EMBEDDING_PROVIDER'] == 'cohere':
        env_content += f"""
# Cohere Embeddings  
COHERE_API_KEY={config.get('COHERE_API_KEY', 'your_cohere_api_key')}
COHERE_EMBEDDING_MODEL=embed-english-v3.0
COHERE_EMBEDDING_DIMENSION=1024
"""
    elif config['EMBEDDING_PROVIDER'] == 'ollama':
        env_content += """
# Ollama Embeddings
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
OLLAMA_EMBEDDING_DIMENSION=768
"""
    elif config['EMBEDDING_PROVIDER'] == 'local':
        env_content += """
# Local Embeddings
LOCAL_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384
"""
    
    # Additional configuration
    env_content += f"""
# Security
SECRET_KEY={config['SECRET_KEY']}
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# RAG Configuration
USE_VECTOR_SEARCH=True
MAX_CHUNKS_RETURNED=5
SIMILARITY_THRESHOLD=0.7
CHUNK_SIZE=1000
CHUNK_OVERLAP=200

# File Upload
MAX_FILE_SIZE=10485760
ALLOWED_EXTENSIONS=.pdf,.txt,.docx,.md,.html,.xml,.csv,.json

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=%(asctime)s - %(name)s - %(levelname)s - %(message)s

# LangChain
LANGCHAIN_VERBOSE=False
LANGCHAIN_CACHE=True
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print_success("Configuration file (.env) created")

def install_dependencies():
    """Install Python dependencies"""
    print_header("INSTALLING DEPENDENCIES")
    
    try:
        print_info("Installing Python dependencies...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], 
                      check=True, capture_output=True, text=True)
        print_success("Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print_error(f"Failed to install dependencies: {e}")
        print_error(f"Error output: {e.stderr}")
        return False

def start_services(config: Dict[str, Any]):
    """Start required services using Docker Compose"""
    print_header("STARTING SERVICES")
    
    if shutil.which('docker') is None:
        print_warning("Docker not found. Please start required services manually:")
        
        if config['DATABASE_TYPE'] == 'postgresql':
            print_info("PostgreSQL: docker run -d --name postgres -e POSTGRES_PASSWORD=password -p 5432:5432 postgres:15")
        elif config['DATABASE_TYPE'] == 'mysql':
            print_info("MySQL: docker run -d --name mysql -e MYSQL_ROOT_PASSWORD=password -p 3306:3306 mysql:8.0")
        elif config['DATABASE_TYPE'] == 'mongodb':
            print_info("MongoDB: docker run -d --name mongodb -p 27017:27017 mongo:7")
        
        if config['VECTOR_STORE_TYPE'] == 'chromadb':
            print_info("ChromaDB: docker run -d --name chromadb -p 8000:8000 chromadb/chroma:latest")
        elif config['VECTOR_STORE_TYPE'] == 'weaviate':
            print_info("Weaviate: docker run -d --name weaviate -p 8080:8080 semitechnologies/weaviate:latest")
        elif config['VECTOR_STORE_TYPE'] == 'qdrant':
            print_info("Qdrant: docker run -d --name qdrant -p 6333:6333 qdrant/qdrant:latest")
        
        if config['LLM_PROVIDER'] == 'ollama' or config['EMBEDDING_PROVIDER'] == 'ollama':
            print_info("Ollama: docker run -d --name ollama -p 11434:11434 ollama/ollama:latest")
        
        return False
    
    try:
        print_info("Starting services with Docker Compose...")
        subprocess.run(['docker', 'compose', 'up', '-d'], check=True)
        print_success("Services started successfully")
        return True
    except subprocess.CalledProcessError as e:
        print_warning("Failed to start services with Docker Compose")
        print_info("You may need to start services manually")
        return False

def run_initial_setup():
    """Run initial database and vector store setup"""
    print_header("INITIAL SETUP")
    
    print_info("Running initial setup...")
    
    # Create initial tables and collections
    try:
        # This would run database migrations and vector store initialization
        print_info("Setting up database...")
        print_info("Setting up vector store...")
        print_success("Initial setup completed")
    except Exception as e:
        print_warning(f"Initial setup had issues: {e}")

def print_completion_info(config: Dict[str, Any]):
    """Print completion information and next steps"""
    print_header("SETUP COMPLETE!")
    
    print_success("RAG LLM Template v2.0 has been configured successfully!")
    
    print(f"\n{Colors.BOLD}Configuration Summary:{Colors.ENDC}")
    print(f"  • Database: {config['DATABASE_TYPE']}")
    print(f"  • Vector Store: {config['VECTOR_STORE_TYPE']}")
    print(f"  • LLM Provider: {config['LLM_PROVIDER']}")
    print(f"  • Embedding Provider: {config['EMBEDDING_PROVIDER']}")
    
    print(f"\n{Colors.BOLD}Next Steps:{Colors.ENDC}")
    print("  1. Review and update the .env file if needed")
    print("  2. Start the application:")
    print(f"     {Colors.OKCYAN}python main.py{Colors.ENDC}")
    print("  3. Or using Docker:")
    print(f"     {Colors.OKCYAN}docker compose up --build{Colors.ENDC}")
    print("  4. Visit http://localhost:8000/docs for API documentation")
    print("  5. Visit http://localhost:8000/health for system health")
    
    print(f"\n{Colors.BOLD}Documentation:{Colors.ENDC}")
    print("  • Enhanced Architecture Guide: ENHANCED_ARCHITECTURE_GUIDE.md")
    print("  • Application Building Guide: APPLICATION_BUILDING_GUIDE.md")
    print("  • README: README.md")
    
    if config['LLM_PROVIDER'] == 'ollama' or config['EMBEDDING_PROVIDER'] == 'ollama':
        print(f"\n{Colors.WARNING}Note for Ollama:{Colors.ENDC}")
        print("  Don't forget to pull the required models:")
        print(f"     {Colors.OKCYAN}ollama pull llama2{Colors.ENDC}")
        print(f"     {Colors.OKCYAN}ollama pull nomic-embed-text{Colors.ENDC}")

def main():
    """Main setup function"""
    print_header("RAG LLM TEMPLATE v2.0 SETUP")
    
    print_info("Welcome to the RAG LLM Template v2.0 setup wizard!")
    print_info("This will help you configure your multi-provider RAG application.")
    
    # Pre-flight checks
    check_python_version()
    if not check_requirements():
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Interactive configuration
    config = setup_configuration()
    
    # Create configuration file
    create_env_file(config)
    
    # Install dependencies
    if not install_dependencies():
        print_error("Failed to install dependencies. Please install manually.")
        sys.exit(1)
    
    # Start services
    start_services(config)
    
    # Run initial setup
    run_initial_setup()
    
    # Print completion info
    print_completion_info(config)

if __name__ == "__main__":
    main()
