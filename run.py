#!/usr/bin/env python3
"""
RAG LLM Template v2.0 - Application Runner
Main entry point for the RAG LLM Template application.
"""

import uvicorn
from config import settings

if __name__ == "__main__":
    # Start the RAG LLM Template application
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        workers=1 if settings.debug else 4,
        server_header=False,
        date_header=False,
        access_log=settings.debug
    )
