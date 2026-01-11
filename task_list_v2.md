5em;
}

.markdown-content code {
    background-color: rgba(0, 0, 0, 0.05);
    padding: 0.2em 0.4em;
    border-radius: 3px;
    font-family: monospace;
}

.markdown-content pre {
    background-color: #f6f8fa;
    padding: 1em;
    border-radius: 6px;
    overflow-x: auto;
}

.markdown-content pre code {
    background-color: transparent;
    padding: 0;
}

/* Scrollbar styling */
::-webkit-scrollbar {
    width: 8px;
}

::-webkit-scrollbar-track {
    background: #f1f1f1;
}

::-webkit-scrollbar-thumb {
    background: #888;
    border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
    background: #555;
}

/* Dark mode support */
@media (prefers-color-scheme: dark) {
    body {
        background-color: #1a1a1a;
        color: #e0e0e0;
    }
    
    .bg-white {
        background-color: #2a2a2a !important;
        color: #e0e0e0;
    }
    
    .bg-gray-100 {
        background-color: #1f1f1f !important;
    }
    
    .bg-gray-200 {
        background-color: #3a3a3a !important;
    }
    
    .markdown-content pre {
        background-color: #2a2a2a;
    }
}
```

---

## 4. Docker Configuration

### Dockerfile
```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies for MinerU and image processing
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/ ./backend/
COPY static/ ./static/

# Create necessary directories
RUN mkdir -p uploads rag_storage_e2e logs

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose port
EXPOSE 8000

# Run server
CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "info"]
```

### docker-compose.yml
```yaml
version: '3.8'

services:
  rag-backend:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: multimodal-rag
    ports:
      - "8000:8000"
    volumes:
      - ./uploads:/app/uploads
      - ./rag_storage_e2e:/app/rag_storage_e2e
      - ./logs:/app/logs
    environment:
      - LLM_BINDING_API_KEY=${LLM_BINDING_API_KEY}
      - OPENAI_BASE_URL=${OPENAI_BASE_URL:-https://api.openai.com/v1}
      - LOG_LEVEL=${LOG_LEVEL:-INFO}
      - MAX_UPLOAD_SIZE_MB=${MAX_UPLOAD_SIZE_MB:-50}
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

networks:
  default:
    name: rag-network
```

### .env.example
```bash
# OpenAI API Configuration
LLM_BINDING_API_KEY=sk-your-openai-api-key-here
OPENAI_BASE_URL=https://api.openai.com/v1

# Application Settings
LOG_LEVEL=INFO
MAX_UPLOAD_SIZE_MB=50

# Optional Model Overrides (uncomment to change defaults)
# EMBEDDING_MODEL=text-embedding-3-large
# LLM_MODEL=gpt-4o-mini
# VISION_MODEL=gpt-4o
# EMBEDDING_DIM=3072
```

---

## 5. Requirements.txt

```txt
# Core Web Framework
fastapi==0.109.0
uvicorn[standard]==0.27.0
python-multipart==0.0.9

# RAG System Dependencies (from multimodal_rag_test.py)
lightrag>=0.0.0b20
openai>=1.12.0
python-dotenv==1.0.1
loguru==0.7.2

# File Processing
aiofiles==23.2.1
pillow==10.2.0

# Data Models
pydantic==2.6.0
pydantic-settings==2.1.0

# Utilities
python-jose[cryptography]==3.3.0
slowapi==0.1.9

# Add any additional dependencies from multimodal_rag_test.py here
```

**Note**: Check `multimodal_rag_test.py` for any missing dependencies (MinerU, raganything, etc.) and add them to requirements.txt.

---

## 6. Implementation Checklist

### Phase 1: Core Backend (Priority 1)
- [ ] Create `backend/rag_engine.py` with RAGEngine class
- [ ] Refactor initialization logic from multimodal_rag_test.py
- [ ] Implement `ingest_document()` method
- [ ] Implement `query()` method
- [ ] Add document metadata tracking
- [ ] Test RAG queries work correctly

### Phase 2: API Endpoints (Priority 1)
- [ ] Create `backend/app.py` with FastAPI setup
- [ ] Implement `POST /api/upload` with file validation
- [ ] Implement `GET /api/documents`
- [ ] Implement `GET /api/documents/{id}/preview`
- [ ] Implement `POST /api/chat` (non-streaming)
- [ ] Add error handling and logging
- [ ] Test all endpoints with curl/Postman

### Phase 3: Streaming Chat (Priority 2)
- [ ] Implement `query_stream()` in RAGEngine
- [ ] Implement `POST /api/chat/stream` with SSE
- [ ] Test streaming with EventSource client
- [ ] Add proper error handling in stream

### Phase 4: Frontend Base (Priority 2)
- [ ] Create `static/index.html` with layout
- [ ] Create `static/css/style.css` with base styles
- [ ] Create `static/js/app.js` with APIClient class
- [ ] Implement document list loading
- [ ] Implement file upload UI
- [ ] Test upload flow end-to-end

### Phase 5: Chat Interface (Priority 2)
- [ ] Implement chat message rendering
- [ ] Implement send message functionality
- [ ] Connect to streaming endpoint
- [ ] Add typing indicator
- [ ] Add markdown rendering with marked.js
- [ ] Add auto-scroll on new messages

### Phase 6: Document Preview (Priority 3)
- [ ] Implement preview modal UI
- [ ] Add click handlers on document items
- [ ] Implement preview for images (base64)
- [ ] Implement preview for PDFs (iframe or PDF.js)
- [ ] Implement preview for text content
- [ ] Add close modal functionality

### Phase 7: Polish & UX (Priority 3)
- [ ] Add loading states and spinners
- [ ] Add error toast notifications
- [ ] Add success confirmations
- [ ] Improve mobile responsive design
- [ ] Add dark mode support
- [ ] Add keyboard shortcuts
- [ ] Character counter on input
- [ ] Disable send button when processing

### Phase 8: Docker & Deployment (Priority 1)
- [ ] Create Dockerfile
- [ ] Create docker-compose.yml
- [ ] Create .env.example
- [ ] Test `docker-compose up` from scratch
- [ ] Verify volume persistence
- [ ] Test health check endpoint

### Phase 9: Documentation (Priority 3)
- [ ] Write comprehensive README.md
- [ ] Document API endpoints
- [ ] Add setup instructions
- [ ] Add troubleshooting section
- [ ] Add architecture diagrams

---

## 7. Critical Implementation Notes

### Backend Best Practices

**DO:**
- ✅ Use `async def` for all I/O operations
- ✅ Use `BackgroundTasks` for long-running operations (document ingestion)
- ✅ Validate file types and sizes before processing
- ✅ Use structured logging with JSON format
- ✅ Add proper exception handling with try/except
- ✅ Use `asyncio.Lock()` to prevent concurrent RAG operations
- ✅ Return meaningful error messages with status codes

**DON'T:**
- ❌ Block the event loop with synchronous operations
- ❌ Save uploaded files to `/tmp` (use persistent volume)
- ❌ Expose full stack traces in API responses
- ❌ Hardcode file paths (use environment variables)
- ❌ Forget to close file handles
- ❌ Allow unlimited file upload sizes

### Frontend Best Practices

**DO:**
- ✅ Sanitize user input before rendering
- ✅ Use `textContent` for user-generated content
- ✅ Show loading states during async operations
- ✅ Implement proper error handling with user-friendly messages
- ✅ Auto-scroll chat on new messages
- ✅ Disable input while processing
- ✅ Use EventSource for SSE properly

**DON'T:**
- ❌ Use `innerHTML` for user input (XSS vulnerability)
- ❌ Block UI thread with heavy operations
- ❌ Forget to handle network errors
- ❌ Leave broken state if stream fails
- ❌ Forget to clean up EventSource connections

### Docker Best Practices

**DO:**
- ✅ Use specific Python version (3.10-slim)
- ✅ Use `.dockerignore` to exclude unnecessary files
- ✅ Create volumes for persistent data
- ✅ Add health checks
- ✅ Use environment variables for configuration
- ✅ Set restart policy to `unless-stopped`

**DON'T:**
- ❌ Include `.env` file in Docker image
- ❌ Run as root user in container
- ❌ Use `latest` tags for base images
- ❌ Forget to clean up apt cache
- ❌ Skip health check implementation

---

## 8. Testing Instructions

### Manual Testing Workflow

1. **Start the application**:
   ```bash
   docker-compose up --build
   ```

2. **Verify health**:
   ```bash
   curl http://localhost:8000/health
   ```

3. **Test document upload**:
   ```bash
   curl -X POST http://localhost:8000/api/upload \
     -F "file=@test.pdf"
   ```

4. **Test document list**:
   ```bash
   curl http://localhost:8000/api/documents
   ```

5. **Test chat (non-streaming)**:
   ```bash
   curl -X POST http://localhost:8000/api/chat \
     -H "Content-Type: application/json" \
     -d '{"message": "What is this document about?"}'
   ```

6. **Test streaming chat**:
   ```bash
   curl -N -X POST http://localhost:8000/api/chat/stream \
     -H "Content-Type: application/json" \
     -d '{"message": "Summarize the document"}'
   ```

### Frontend Testing

1. Open browser to `http://localhost:8000`
2. Click "Upload Document" and select a PDF
3. Wait for upload confirmation
4. Verify document appears in sidebar
5. Click document to view preview
6. Type a message in chat input
7. Click Send and verify streaming response
8. Test markdown rendering (code blocks, lists)
9. Test on mobile device (responsive design)

### Edge Cases to Test

- [ ] Upload file >50MB (should fail with 413)
- [ ] Upload invalid file type (should fail with 400)
- [ ] Send empty message (should be disabled)
- [ ] Send message while processing (should be disabled)
- [ ] Network disconnection during stream
- [ ] Preview non-existent document (should show 404)
- [ ] Restart container (persistence check)
- [ ] Multiple concurrent uploads
- [ ] Long document processing (background task)

---

## 9. Troubleshooting Guide

### Common Issues

**Issue**: `ImportError: No module named 'lightrag'`
**Solution**: Ensure all dependencies from multimodal_rag_test.py are in requirements.txt

**Issue**: Upload fails with "Processing error"
**Solution**: Check logs for MinerU errors, may need additional system dependencies

**Issue**: Streaming stops mid-response
**Solution**: Check for exceptions in async generator, add proper error handling

**Issue**: Documents not persisting after restart
**Solution**: Verify Docker volumes are properly mounted

**Issue**: Preview modal not showing images
**Solution**: Check base64 encoding and MIME type in preview endpoint

**Issue**: CORS errors in browser console
**Solution**: Verify CORS middleware is configured in FastAPI app

**Issue**: High memory usage
**Solution**: Implement session cleanup for old conversations

---

## 10. Performance Requirements

### Response Time Targets
- Document list load: <1s
- File upload (10MB): <30s total (including processing)
- Chat first token: <2s
- Document preview: <500ms
- Health check: <100ms

### Resource Limits
- Max upload size: 50MB
- Max concurrent uploads: 3
- Max message length: 2000 characters
- Session timeout: 1 hour inactive
- Max documents in storage: 1000 (configurable)

---

## 11. Future Enhancements (Out of Scope)

These features are NOT required for initial implementation but can be added later:

- User authentication and multi-tenancy
- Export chat history
- Multiple chat sessions per user
- Advanced search in documents
- Document tagging and organization
- Batch document upload
- PDF annotation support
- WebSocket for real-time updates
- Rate limiting per user
- Metrics and monitoring dashboard

---

## 12. Deliverables Summary

At completion, the project should contain:

```
project/
├── backend/
│   ├── __init__.py
│   ├── app.py              # ✅ FastAPI server
│   ├── rag_engine.py       # ✅ RAGEngine class
│   ├── models.py           # ✅ Pydantic models
│   └── utils.py            # ✅ Utility functions
├── static/
│   ├── index.html          # ✅ Main UI
│   ├── css/
│   │   └── style.css       # ✅ Styles
│   └── js/
│       └── app.js          # ✅ Frontend logic
├── requirements.txt        # ✅ Python dependencies
├── Dockerfile              # ✅ Container config
├── docker-compose.yml      # ✅ Orchestration
├── .env.example            # ✅ Environment template
├── .dockerignore           # ✅ Docker ignore rules
├── .gitignore              # ✅ Git ignore rules
└── README.md               # ✅ Documentation
```

### Validation Criteria

The implementation is complete when:

1. ✅ `docker-compose up` starts the application successfully
2. ✅ Documents can be uploaded via web interface
3. ✅ Uploaded documents appear in sidebar
4. ✅ Chat queries return relevant answers with sources
5. ✅ Streaming responses work smoothly
6. ✅ Document previews display correctly
7. ✅ UI is responsive on mobile and desktop
8. ✅ Error messages are user-friendly
9. ✅ Application persists data across restarts
10. ✅ All endpoints documented in README

---

## 13. Additional Context

### RAG System Details

The RAG system uses:
- **Parser**: MinerU for multimodal document parsing
- **Embeddings**: OpenAI text-embedding-3-large (3072 dimensions)
- **LLM**: GPT-4o-mini for text generation
- **Vision Model**: GPT-4o for image understanding
- **Vector Store**: LightRAG internal storage
- **Retrieval Modes**: local, global, hybrid

### Document Processing Flow

1. User uploads document via web UI
2. File saved to `uploads/` directory
3. Background task triggers RAGEngine.ingest_document()
4. MinerU parses document (text + images + tables)
5. Content chunked and embedded
6. Embeddings stored in `rag_storage_e2e/`
7. Metadata saved for retrieval
8. UI notified of completion

### Query Processing Flow

1. User submits question via chat
2. Backend receives message at `/api/chat/stream`
3. RAGEngine.query_stream() called
4. Relevant chunks retrieved from vector DB
5. Context + question sent to LLM
6. Response streamed back via SSE
7. Sources identified and returned
8. Frontend renders response with markdown

---

## Final Notes

- Focus on **functionality over aesthetics** initially
- Prioritize **streaming chat** as it greatly improves UX
- Ensure **proper error handling** at every level
- Test **end-to-end workflow** frequently
- Keep **code modular and well-documented**
- Follow **async/await patterns** consistently

Good luck! 🚀