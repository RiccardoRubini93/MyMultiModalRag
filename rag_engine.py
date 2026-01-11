"""
RAG Engine - Wrapper class for RAGAnything

This module provides a simplified interface to the RAGAnything multimodal RAG system
for use in web applications.
"""

import os
import asyncio
import logging
import hashlib
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from lightrag.llm.openai import openai_complete_if_cache, openai_embed
from lightrag.utils import EmbeddingFunc
from raganything import RAGAnything, RAGAnythingConfig
from dotenv import load_dotenv

# Load environment variables from .env ONLY if they are not already set
# This ensures Docker environment variables take precedence
load_dotenv(dotenv_path=".env", override=False)

# Configuration from environment with OpenAI defaults
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-large")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "3072"))
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
VISION_MODEL = os.getenv("VISION_MODEL", "gpt-4o")
WORKING_DIR = os.getenv("RAG_STORAGE_DIR", "./rag_storage")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "./ui_output")
LLM_BINDING_HOST = os.getenv("LLM_BINDING_HOST", "https://api.openai.com/v1")

logger = logging.getLogger(__name__)

# Log configuration at module load
print(f"INFO: RAG Engine Configuration:")
print(f"  EMBEDDING_MODEL: {EMBEDDING_MODEL}")
print(f"  EMBEDDING_DIM: {EMBEDDING_DIM}")
print(f"  LLM_MODEL: {LLM_MODEL}")
print(f"  VISION_MODEL: {VISION_MODEL}")
print(f"  LLM_BINDING_HOST: {LLM_BINDING_HOST}")



@dataclass
class DocumentInfo:
    """Represents a document in the RAG system."""
    id: str
    filename: str
    filepath: str
    file_type: str
    status: str = "indexed"


class RAGEngine:
    """
    Wrapper class for RAGAnything providing a clean API for web applications.
    
    Features:
    - Async query interface
    - Document listing
    - Document upload and indexing
    - Document preview
    """
    
    def __init__(self):
        self.rag: Optional[RAGAnything] = None
        self.api_key = os.getenv("LLM_BINDING_API_KEY")
        self.base_url = LLM_BINDING_HOST if LLM_BINDING_HOST != "https://api.openai.com/v1" else None
        self._documents: Dict[str, DocumentInfo] = {}
        self._initialized = False
        
        # Ensure directories exist
        Path(WORKING_DIR).mkdir(parents=True, exist_ok=True)
        Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
        
    async def initialize(self) -> bool:
        """Initialize the RAG engine with all required components."""
        if self._initialized:
            return True
            
        if not self.api_key:
            logger.error("LLM_BINDING_API_KEY not set in environment")
            return False
            
        try:
            # Create configuration
            config = RAGAnythingConfig(
                working_dir=WORKING_DIR,
                parser="mineru",
                parse_method="auto",
                enable_image_processing=True,
                enable_table_processing=True,
                enable_equation_processing=True
            )
            
            # Create model functions
            async def llm_model_func(prompt, system_prompt=None, history_messages=[], **kwargs):
                return await openai_complete_if_cache(
                    LLM_MODEL, prompt, system_prompt=system_prompt,
                    history_messages=history_messages, api_key=self.api_key,
                    base_url=self.base_url, **kwargs
                )
            
            async def vision_model_func(prompt, system_prompt=None, history_messages=[], 
                                        image_data=None, messages=None, **kwargs):
                if messages:
                    return await openai_complete_if_cache(
                        VISION_MODEL, "", system_prompt=None, history_messages=[],
                        messages=messages, api_key=self.api_key, base_url=self.base_url, **kwargs
                    )
                elif image_data:
                    return await openai_complete_if_cache(
                        VISION_MODEL, "", system_prompt=None, history_messages=[],
                        messages=[{
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}}
                            ]
                        }],
                        api_key=self.api_key, base_url=self.base_url, **kwargs
                    )
                else:
                    return await llm_model_func(prompt, system_prompt, history_messages, **kwargs)
            
            embedding_func = EmbeddingFunc(
                embedding_dim=EMBEDDING_DIM,
                max_token_size=8192,
                func=lambda texts: openai_embed(
                    texts, model=EMBEDDING_MODEL,
                    api_key=self.api_key, base_url=self.base_url
                )
            )
            
            # Initialize RAGAnything
            self.rag = RAGAnything(
                config=config,
                llm_model_func=llm_model_func,
                vision_model_func=vision_model_func,
                embedding_func=embedding_func
            )
            
            # Load existing documents from storage
            self._load_documents_from_storage()
            
            self._initialized = True
            logger.info("RAG Engine initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize RAG Engine: {e}")
            return False
    
    def _load_documents_from_storage(self):
        """Load document list from the output directory."""
        output_path = Path(OUTPUT_DIR)
        if not output_path.exists():
            return
            
        # Scan for processed documents
        for item in output_path.iterdir():
            if item.is_dir():
                # Each subdirectory represents a processed document
                doc_id = item.name
                # Try to find the original filename from metadata or use directory name
                self._documents[doc_id] = DocumentInfo(
                    id=doc_id,
                    filename=doc_id,
                    filepath=str(item),
                    file_type="unknown",
                    status="indexed"
                )
    
    async def query(self, message: str, mode: str = "hybrid") -> str:
        """
        Execute a RAG query.
        
        Args:
            message: The user's question
            mode: Query mode (hybrid, local, global, naive)
            
        Returns:
            The RAG response string
        """
        if not self._initialized:
            await self.initialize()
            
        if not self.rag:
            return "Error: RAG engine not initialized. Please check your API key."
            
        try:
            result = await self.rag.aquery(message, mode=mode)
            return result
        except Exception as e:
            logger.error(f"Query error: {e}")
            return f"Error processing query: {str(e)}"
    
    async def upload_document(self, filename: str, file_content: bytes) -> Dict[str, Any]:
        """
        Upload and index a new document.
        
        Args:
            filename: Original filename
            file_content: File bytes
            
        Returns:
            Dict with document info and status
        """
        if not self._initialized:
            await self.initialize()
            
        if not self.rag:
            return {"success": False, "error": "RAG engine not initialized"}
            
        try:
            # Generate document ID from content hash
            doc_id = hashlib.md5(file_content).hexdigest()[:12]
            
            # Save file temporarily
            temp_dir = Path(OUTPUT_DIR) / "uploads"
            temp_dir.mkdir(parents=True, exist_ok=True)
            temp_path = temp_dir / filename
            
            with open(temp_path, "wb") as f:
                f.write(file_content)
            
            # Get file extension
            file_ext = Path(filename).suffix.lower()
            
            # Create output directory for this document
            doc_output_dir = Path(OUTPUT_DIR) / doc_id
            doc_output_dir.mkdir(parents=True, exist_ok=True)
            
            # Process the document
            logger.info(f"Processing document: {filename}")
            await self.rag.process_document_complete(
                file_path=str(temp_path),
                output_dir=str(doc_output_dir),
                parse_method="auto"
            )
            
            # Store document info
            doc_info = DocumentInfo(
                id=doc_id,
                filename=filename,
                filepath=str(doc_output_dir),
                file_type=file_ext,
                status="indexed"
            )
            self._documents[doc_id] = doc_info
            
            return {
                "success": True,
                "document": {
                    "id": doc_id,
                    "filename": filename,
                    "status": "indexed"
                }
            }
            
        except Exception as e:
            logger.error(f"Document upload error: {e}")
            return {"success": False, "error": str(e)}
    
    def get_documents(self) -> List[Dict[str, Any]]:
        """
        Get list of all indexed documents.
        
        Returns:
            List of document info dicts
        """
        return [
            {
                "id": doc.id,
                "filename": doc.filename,
                "file_type": doc.file_type,
                "status": doc.status
            }
            for doc in self._documents.values()
        ]
    
    def get_document_preview(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """
        Get preview content for a document.
        
        Args:
            doc_id: Document identifier
            
        Returns:
            Dict with preview content or None if not found
        """
        if doc_id not in self._documents:
            return None
            
        doc = self._documents[doc_id]
        doc_path = Path(doc.filepath)
        
        preview_content = {
            "id": doc_id,
            "filename": doc.filename,
            "type": "text",
            "content": ""
        }
        
        # Try to find markdown or text content
        md_files = list(doc_path.glob("*.md"))
        if md_files:
            with open(md_files[0], "r", encoding="utf-8") as f:
                content = f.read()
                # Limit preview length
                preview_content["content"] = content[:5000]
                preview_content["type"] = "markdown"
                return preview_content
        
        txt_files = list(doc_path.glob("*.txt"))
        if txt_files:
            with open(txt_files[0], "r", encoding="utf-8") as f:
                content = f.read()
                preview_content["content"] = content[:5000]
                return preview_content
        
        # Check for images
        img_files = list(doc_path.glob("*.png")) + list(doc_path.glob("*.jpg"))
        if img_files:
            preview_content["type"] = "image"
            preview_content["content"] = str(img_files[0])
            return preview_content
            
        return preview_content
    
    async def close(self):
        """Clean up resources."""
        if self.rag:
            self.rag.close()
            self._initialized = False


# Global engine instance
_engine: Optional[RAGEngine] = None


def get_engine() -> RAGEngine:
    """Get the global RAG engine instance."""
    global _engine
    if _engine is None:
        _engine = RAGEngine()
    return _engine
