"""
Enhanced Logging Configuration for RAG LLM Template v2.0
Centralized logging with performance tracking and structured logging
"""

import logging
import sys
from typing import Any, Dict, Optional
from datetime import datetime
import json
from pathlib import Path


# Create logs directory if it doesn't exist
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)


class CustomFormatter(logging.Formatter):
    """Custom formatter with color support for console output"""
    
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m'       # Reset
    }
    
    def format(self, record):
        if sys.stdout.isatty():
            levelname = record.levelname
            if levelname in self.COLORS:
                record.levelname = f"{self.COLORS[levelname]}{levelname}{self.COLORS['RESET']}"
        return super().format(record)


class StructuredLogger:
    """Structured logger for better log analysis"""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.setup_logger()
    
    def setup_logger(self):
        """Setup logger with console and file handlers"""
        if self.logger.handlers:
            return
        
        # Set level from environment or default to INFO
        import os
        log_level = os.getenv("LOG_LEVEL", "INFO").upper()
        self.logger.setLevel(getattr(logging, log_level, logging.INFO))
        
        # Console handler with custom formatter
        console_handler = logging.StreamHandler(sys.stdout)
        console_formatter = CustomFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler for structured logs
        file_handler = logging.FileHandler(LOG_DIR / "app.log", encoding='utf-8')
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)
        
        # JSON file handler for structured logs
        json_handler = logging.FileHandler(LOG_DIR / "app.json", encoding='utf-8')
        json_handler.setFormatter(logging.Formatter('%(message)s'))
        json_handler.addFilter(self._json_filter)
        self.logger.addHandler(json_handler)
    
    def _json_filter(self, record):
        """Filter to convert log records to JSON"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        if hasattr(record, 'extra_data'):
            log_data.update(record.extra_data)
        
        record.msg = json.dumps(log_data)
        record.args = ()
        return True
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self.logger.debug(message, extra={'extra_data': kwargs})
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        self.logger.info(message, extra={'extra_data': kwargs})
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        self.logger.warning(message, extra={'extra_data': kwargs})
    
    def error(self, message: str, **kwargs):
        """Log error message"""
        self.logger.error(message, extra={'extra_data': kwargs})
    
    def critical(self, message: str, **kwargs):
        """Log critical message"""
        self.logger.critical(message, extra={'extra_data': kwargs})
    
    def exception(self, message: str, **kwargs):
        """Log exception with traceback"""
        self.logger.exception(message, extra={'extra_data': kwargs})


# Create main logger instance
logger = StructuredLogger("rag_llm_template")


# Performance tracking functions
def log_performance(
    operation: str,
    duration: float,
    **kwargs
):
    """Log performance metrics"""
    logger.info(
        f"Performance: {operation}",
        operation=operation,
        duration_seconds=duration,
        **kwargs
    )


def log_llm_request(
    provider: str,
    model: str,
    tokens: int,
    response_time: float,
    success: bool,
    **kwargs
):
    """Log LLM request metrics"""
    logger.info(
        f"LLM Request: {provider}/{model}",
        provider=provider,
        model=model,
        tokens=tokens,
        response_time_seconds=response_time,
        success=success,
        **kwargs
    )


def log_vector_operation(
    operation: str,
    store_type: str,
    documents_count: int,
    duration: float,
    **kwargs
):
    """Log vector store operations"""
    logger.info(
        f"Vector Operation: {operation}",
        operation=operation,
        store_type=store_type,
        documents_count=documents_count,
        duration_seconds=duration,
        **kwargs
    )


def log_api_request(
    method: str,
    path: str,
    status_code: int,
    response_time: float,
    user_id: Optional[int] = None,
    **kwargs
):
    """Log API request"""
    logger.info(
        f"API Request: {method} {path}",
        method=method,
        path=path,
        status_code=status_code,
        response_time_seconds=response_time,
        user_id=user_id,
        **kwargs
    )


def log_error(
    error_type: str,
    error_message: str,
    component: str,
    **kwargs
):
    """Log error with context"""
    logger.error(
        f"Error in {component}: {error_type}",
        error_type=error_type,
        error_message=error_message,
        component=component,
        **kwargs
    )


def log_document_processing(
    document_id: str,
    stage: str,
    success: bool = True,
    **kwargs
):
    """Log a document processing stage"""
    logger.info(
        f"Document Processing: {stage}",
        document_id=document_id,
        stage=stage,
        success=success,
        **kwargs
    )


# Create specialized loggers for different components
database_logger = StructuredLogger("rag_llm_template.database")
llm_logger = StructuredLogger("rag_llm_template.llm")
vector_logger = StructuredLogger("rag_llm_template.vector")
api_logger = StructuredLogger("rag_llm_template.api")
auth_logger = StructuredLogger("rag_llm_template.auth")


# Convenience function to get a logger for a module
def get_logger(name: str) -> StructuredLogger:
    """Get a logger instance for a specific module"""
    return StructuredLogger(f"rag_llm_template.{name}")


# Export main logger methods for backward compatibility
debug = logger.debug
info = logger.info
warning = logger.warning
error = logger.error
critical = logger.critical
exception = logger.exception
