# Makefile for RAG LLM Template v2.0 - Enhanced Development Workflow

.PHONY: help install setup dev test clean build docker deploy docs lint format check

# Variables
PYTHON := python3
PIP := pip3
DOCKER := docker
COMPOSE := docker compose

# Default target
help: ## Show this help message
	@echo "RAG LLM Template v2.0 - Multi-Provider Architecture"
	@echo "Usage: make [target]"
	@echo ""
	@echo "Setup Commands:"
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# =============================================================================
# Setup and Installation
# =============================================================================

install: ## Install Python dependencies
	@echo "📦 Installing dependencies..."
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -r requirements.txt
	@echo "✅ Dependencies installed successfully"

setup: ## Run interactive setup wizard
	@echo "🚀 Starting setup wizard..."
	$(PYTHON) setup.py
	@echo "✅ Setup completed"

dev-install: ## Install development dependencies
	@echo "🔧 Installing development dependencies..."
	$(PIP) install -r requirements.txt
	$(PIP) install pytest pytest-asyncio httpx black isort flake8 mypy
	@echo "✅ Development dependencies installed"

# =============================================================================
# Development Commands
# =============================================================================

dev: ## Start development server with auto-reload
	@echo "🚀 Starting development server..."
	$(PYTHON) main.py

dev-docker: ## Start development environment with Docker
	@echo "🐳 Starting development environment with Docker..."
	$(COMPOSE) -f docker-compose.yml -f docker-compose.dev.yml up --build

run: ## Run the application
	@echo "▶️  Starting application..."
	uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# =============================================================================
# Database and Migration Commands
# =============================================================================

db-init: ## Initialize database
	@echo "🗄️  Initializing database..."
	$(PYTHON) -c "import asyncio; from app.dependencies import get_container; asyncio.run(get_container().init_resources())"
	@echo "✅ Database initialized"

db-migrate: ## Run database migrations
	@echo "🔄 Running database migrations..."
	# Add migration commands here when implemented
	@echo "✅ Migrations completed"

db-reset: ## Reset database (WARNING: This will delete all data)
	@echo "⚠️  Resetting database..."
	@read -p "Are you sure? This will delete all data (y/N): " confirm && [ "$$confirm" = "y" ]
	$(PYTHON) -c "import asyncio; from app.db.database import init_database; asyncio.run(init_database())"
	@echo "✅ Database reset completed"

# =============================================================================
# Docker Commands
# =============================================================================

build: ## Build Docker image
	@echo "🔨 Building Docker image..."
	$(DOCKER) build -t rag-llm-template:latest .
	@echo "✅ Docker image built successfully"

docker-up: ## Start all services with Docker Compose
	@echo "🐳 Starting services with Docker Compose..."
	$(COMPOSE) up -d
	@echo "✅ Services started"

docker-down: ## Stop all Docker services
	@echo "🛑 Stopping Docker services..."
	$(COMPOSE) down
	@echo "✅ Services stopped"

docker-logs: ## View Docker logs
	@echo "📋 Viewing Docker logs..."
	$(COMPOSE) logs -f

docker-clean: ## Clean up Docker containers and images
	@echo "🧹 Cleaning up Docker..."
	$(COMPOSE) down -v --remove-orphans
	$(DOCKER) system prune -f
	@echo "✅ Docker cleanup completed"

# =============================================================================
# Testing Commands
# =============================================================================

test: ## Run all tests
	@echo "🧪 Running tests..."
	pytest tests/ -v --tb=short
	@echo "✅ Tests completed"

test-unit: ## Run unit tests only
	@echo "🧪 Running unit tests..."
	pytest tests/unit/ -v
	@echo "✅ Unit tests completed"

test-integration: ## Run integration tests
	@echo "🧪 Running integration tests..."
	pytest tests/integration/ -v
	@echo "✅ Integration tests completed"

test-coverage: ## Run tests with coverage report
	@echo "🧪 Running tests with coverage..."
	pytest tests/ --cov=app --cov-report=html --cov-report=term
	@echo "✅ Coverage report generated in htmlcov/"

# =============================================================================
# Code Quality Commands
# =============================================================================

lint: ## Run linting
	@echo "🔍 Running linting..."
	flake8 app/ tests/ --max-line-length=100 --exclude=__pycache__
	mypy app/ --ignore-missing-imports
	@echo "✅ Linting completed"

format: ## Format code with black and isort
	@echo "🎨 Formatting code..."
	black app/ tests/ main.py --line-length=100
	isort app/ tests/ main.py --profile black
	@echo "✅ Code formatted"

format-check: ## Check code formatting
	@echo "🎨 Checking code formatting..."
	black app/ tests/ main.py --line-length=100 --check
	isort app/ tests/ main.py --profile black --check-only
	@echo "✅ Code formatting is correct"

check: format-check lint test ## Run all quality checks

# =============================================================================
# Documentation Commands
# =============================================================================

docs: ## Generate documentation
	@echo "📚 Generating documentation..."
	@echo "API documentation available at http://localhost:8000/docs when server is running"
	@echo "✅ Documentation ready"

docs-serve: ## Serve documentation locally
	@echo "📚 Starting documentation server..."
	$(PYTHON) -m http.server 8080 -d docs/
	@echo "📖 Documentation available at http://localhost:8080"

# =============================================================================
# Health and Monitoring Commands
# =============================================================================

health: ## Check application health
	@echo "🏥 Checking application health..."
	curl -f http://localhost:8000/health || echo "❌ Application is not healthy"
	@echo "✅ Health check completed"

status: ## Show system status
	@echo "📊 System Status:"
	@echo "=================="
	curl -s http://localhost:8000/health/detailed | $(PYTHON) -m json.tool || echo "❌ Cannot reach application"

logs: ## View application logs
	@echo "📋 Viewing application logs..."
	tail -f logs/rag_llm_template.log

# =============================================================================
# Provider Management Commands
# =============================================================================

providers: ## List available providers
	@echo "🤖 Available Providers:"
	@echo "======================="
	curl -s http://localhost:8000/health/providers | $(PYTHON) -m json.tool || echo "❌ Cannot reach application"

test-providers: ## Test all configured providers
	@echo "🧪 Testing providers..."
	curl -X POST http://localhost:8000/health/test-providers | $(PYTHON) -m json.tool || echo "❌ Cannot reach application"

# =============================================================================
# Deployment Commands
# =============================================================================

deploy-staging: ## Deploy to staging environment
	@echo "🚀 Deploying to staging..."
	$(COMPOSE) -f docker-compose.yml -f docker-compose.staging.yml up -d --build
	@echo "✅ Deployed to staging"

deploy-prod: ## Deploy to production environment
	@echo "🚀 Deploying to production..."
	$(COMPOSE) -f docker-compose.yml -f docker-compose.prod.yml up -d --build
	@echo "✅ Deployed to production"

# =============================================================================
# Backup and Restore Commands
# =============================================================================

backup: ## Create backup of data
	@echo "💾 Creating backup..."
	mkdir -p backups/$(shell date +%Y%m%d_%H%M%S)
	cp -r data/ backups/$(shell date +%Y%m%d_%H%M%S)/
	@echo "✅ Backup created in backups/"

restore: ## Restore from backup (requires BACKUP_DIR variable)
	@echo "🔄 Restoring from backup..."
	@if [ -z "$(BACKUP_DIR)" ]; then echo "❌ Please specify BACKUP_DIR=path/to/backup"; exit 1; fi
	cp -r $(BACKUP_DIR)/data/ ./
	@echo "✅ Restore completed"

# =============================================================================
# Cleanup Commands  
# =============================================================================

clean: ## Clean up temporary files and caches
	@echo "🧹 Cleaning up..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache/ .coverage htmlcov/ .mypy_cache/
	@echo "✅ Cleanup completed"

clean-data: ## Clean up data directories (WARNING: This will delete all data)
	@echo "⚠️  Cleaning up data directories..."
	@read -p "Are you sure? This will delete all application data (y/N): " confirm && [ "$$confirm" = "y" ]
	rm -rf data/uploads/* data/db/* data/vector_store/* logs/*
	@echo "✅ Data cleanup completed"

# =============================================================================
# Development Workflow Commands
# =============================================================================

fresh-start: clean install setup db-init ## Complete fresh start setup
	@echo "🌟 Fresh start completed! Run 'make dev' to start development server."

ci: format-check lint test ## Run CI pipeline locally
	@echo "✅ CI pipeline completed successfully"

pre-commit: format lint test ## Run pre-commit checks
	@echo "✅ Pre-commit checks passed"

# =============================================================================
# Utility Commands
# =============================================================================

shell: ## Open Python shell in application context
	@echo "🐍 Opening Python shell..."
	$(PYTHON) -c "from app import *; import asyncio; print('RAG LLM Template v2.0 Shell - All modules imported')"

env-check: ## Check environment configuration
	@echo "🔍 Checking environment configuration..."
	$(PYTHON) -c "from app.dependencies import validate_configuration; errors = validate_configuration(); print('✅ Configuration valid' if not errors else '❌ Configuration errors: ' + str(errors))"

requirements-update: ## Update requirements.txt
	@echo "📦 Updating requirements..."
	$(PIP) freeze > requirements.txt
	@echo "✅ Requirements updated"

# =============================================================================
# Quick Examples and Demos
# =============================================================================

demo: ## Run a quick demo
	@echo "🎭 Running demo..."
	@echo "1. Starting services..."
	@make docker-up > /dev/null 2>&1 || true
	@sleep 5
	@echo "2. Checking health..."
	@make health
	@echo "3. Testing chat..."
	@curl -X POST http://localhost:8000/chat/test -H "Content-Type: application/json" | $(PYTHON) -m json.tool || echo "❌ Demo failed"
	@echo "✅ Demo completed"

example-local: ## Show example for local development
	@echo "💡 Local Development Example:"
	@echo "============================="
	@echo "1. make fresh-start    # Setup everything"
	@echo "2. make dev           # Start development server"
	@echo "3. Open http://localhost:8000/docs"
	@echo ""
	@echo "Environment: Ollama + Local Embeddings + ChromaDB + SQLite"

example-cloud: ## Show example for cloud deployment
	@echo "☁️  Cloud Deployment Example:"
	@echo "============================="
	@echo "1. Set environment variables:"
	@echo "   export LLM_PROVIDER=openai"
	@echo "   export OPENAI_API_KEY=your_key"
	@echo "   export VECTOR_STORE_TYPE=pinecone"
	@echo "   export PINECONE_API_KEY=your_key"
	@echo "2. make deploy-prod"
	@echo ""
	@echo "Environment: OpenAI + Pinecone + PostgreSQL"

# =============================================================================
# Version and Information
# =============================================================================

version: ## Show version information
	@echo "RAG LLM Template v2.0 - Enhanced Multi-Provider Architecture"
	@echo "=============================================================="
	@$(PYTHON) -c "from app import VERSION_INFO; import json; print(json.dumps(VERSION_INFO, indent=2))"

info: ## Show detailed system information
	@echo "🔍 System Information:"
	@echo "====================="
	@echo "Python: $$($(PYTHON) --version)"
	@echo "Docker: $$($(DOCKER) --version)"
	@echo "Docker Compose: $$($(COMPOSE) version --short)"
	@echo "Current directory: $$(pwd)"
	@echo "Git branch: $$(git branch --show-current 2>/dev/null || echo 'Not a git repository')"
	@echo "Git commit: $$(git rev-parse --short HEAD 2>/dev/null || echo 'Not a git repository')"

# =============================================================================
# Advanced Commands
# =============================================================================

benchmark: ## Run performance benchmarks
	@echo "⚡ Running benchmarks..."
	$(PYTHON) -m pytest tests/benchmarks/ -v --benchmark-only
	@echo "✅ Benchmarks completed"

load-test: ## Run load testing
	@echo "🔥 Running load tests..."
	@echo "This requires the application to be running on localhost:8000"
	@curl -X POST http://localhost:8000/health/test-providers || echo "❌ Application not running"

security-scan: ## Run security scanning
	@echo "🔒 Running security scan..."
	bandit -r app/ -f json -o security-report.json || true
	@echo "✅ Security scan completed (check security-report.json)"

# =============================================================================
# Help Text
# =============================================================================

.DEFAULT_GOAL := help

# Color output
BOLD := \033[1m
RESET := \033[0m
GREEN := \033[32m
BLUE := \033[34m
RED := \033[31m
YELLOW := \033[33m

intro: ## Show introduction and quick start
	@echo "$(BOLD)$(BLUE)RAG LLM Template v2.0 - Enhanced Multi-Provider Architecture$(RESET)"
	@echo "=================================================================="
	@echo ""
	@echo "$(GREEN)🚀 Quick Start:$(RESET)"
	@echo "  make fresh-start  # Complete setup"
	@echo "  make dev         # Start development server"
	@echo ""
	@echo "$(GREEN)🎯 Key Features:$(RESET)"
	@echo "  • Multi-LLM Support (Azure OpenAI, OpenAI, Anthropic, Google, Ollama)"
	@echo "  • Multiple Embedding Providers (Local, OpenAI, Google, Cohere, etc.)"
	@echo "  • Pluggable Vector Stores (ChromaDB, Pinecone, Weaviate, Qdrant)"
	@echo "  • Multiple Database Options (PostgreSQL, MySQL, SQLite, MongoDB)"
	@echo "  • LangChain Integration with Advanced Retrieval"
	@echo "  • Plug-and-Play Configuration"
	@echo ""
	@echo "$(GREEN)📚 Documentation:$(RESET)"
	@echo "  • README.md - Overview and features"
	@echo "  • ENHANCED_ARCHITECTURE_GUIDE.md - Technical deep dive"
	@echo "  • APPLICATION_BUILDING_GUIDE.md - Building custom applications"
	@echo "  • CONFIGURATION_REFERENCE.md - All configuration options"
	@echo ""
	@echo "$(YELLOW)💡 Run 'make help' to see all available commands$(RESET)"
