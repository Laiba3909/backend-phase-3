# @specs/architecture.md
# @specs/api/rest-endpoints.md
"""
FastAPI application entry point.
Sets up the Todo application with all routes, middleware, and configurations.
"""

import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlmodel import SQLModel

from backend.config import settings
from backend.db import engine

# Import routers
from backend.routes import auth, tasks, chat

# Import models to ensure they're registered with SQLModel
from backend.models import User, Task, ChatSession, ChatMessage


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager for database initialization and cleanup."""
    print("🚀 Starting up...")
    # Create database tables
    SQLModel.metadata.create_all(engine)
    print("✅ Database tables created")
    yield
    print("🛑 Shutting down...")


app = FastAPI(
    title="Todo Application API",
    description="A full-stack Todo app with AI chatbot integration",
    version="1.0.0",
    lifespan=lifespan
)

# 🔥 CRITICAL: CORS Configuration - Fixed!
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Test endpoint for debugging
@app.get("/test")
async def test_endpoint():
    """Test endpoint to verify backend is working."""
    return {
        "message": "Backend is working!",
        "timestamp": datetime.utcnow().isoformat(),
        "status": "healthy"
    }

# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with consistent response format."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.status_code,
                "message": exc.detail,
            }
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    import traceback
    print(f"Unhandled exception: {exc}")
    print(traceback.format_exc())
    
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",
            }
        }
    )


# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["authentication"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["tasks"])
app.include_router(chat.router, prefix="/api", tags=["chat"])


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {"status": "healthy", "service": "todo-api", "timestamp": datetime.utcnow().isoformat()}


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Todo Application API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "test": "/test"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )