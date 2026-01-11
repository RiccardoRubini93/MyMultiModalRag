"""
FastAPI Backend for RAG-Anything Chat Interface

Provides REST API endpoints for:
- Document listing and preview
- Document upload and indexing
- Chat/Query interface
"""

import os
import logging
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from rag_engine import get_engine, RAGEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# Request/Response Models
class ChatRequest(BaseModel):
    message: str
    mode: str = "hybrid"


class ChatResponse(BaseModel):
    response: str
    success: bool = True


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    status: str


class UploadResponse(BaseModel):
    success: bool
    document: Optional[dict] = None
    error: Optional[str] = None


# Lifespan handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize RAG engine on startup."""
    logger.info("Starting RAG-Anything API Server...")
    engine = get_engine()
    success = await engine.initialize()
    if success:
        logger.info("RAG Engine initialized successfully")
    else:
        logger.warning("RAG Engine failed to initialize - check API key")
    yield
    # Cleanup on shutdown
    logger.info("Shutting down RAG-Anything API Server...")
    engine = get_engine()
    await engine.close()


# Create FastAPI app
app = FastAPI(
    title="RAG-Anything Chat API",
    description="Multimodal RAG Chat Interface API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# API Routes
@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "rag-anything"}


@app.get("/api/documents")
async def list_documents():
    """Get list of all indexed documents."""
    engine = get_engine()
    documents = engine.get_documents()
    return {"documents": documents}


@app.get("/api/documents/{doc_id}/preview")
async def get_document_preview(doc_id: str):
    """Get preview content for a specific document."""
    engine = get_engine()
    preview = engine.get_document_preview(doc_id)
    
    if preview is None:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return preview


@app.post("/api/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and index a new document."""
    engine = get_engine()
    
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    # Read file content
    content = await file.read()
    
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file")
    
    # Check file size (max 50MB)
    max_size = 50 * 1024 * 1024
    if len(content) > max_size:
        raise HTTPException(status_code=400, detail="File too large (max 50MB)")
    
    # Process the upload
    result = await engine.upload_document(file.filename, content)
    
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "Upload failed"))
    
    return result


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Process a chat message through the RAG system."""
    engine = get_engine()
    
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Empty message")
    
    try:
        response = await engine.query(request.message, mode=request.mode)
        return ChatResponse(response=response, success=True)
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Static file serving
static_dir = Path(__file__).parent / "static"


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    """Serve the main HTML page."""
    index_path = static_dir / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    else:
        return HTMLResponse(
            content="<h1>RAG-Anything</h1><p>Static files not found. Please ensure the static/ directory exists.</p>",
            status_code=200
        )


# Mount static files (CSS, JS, etc.)
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    uvicorn.run(app, host=host, port=port, reload=False)
