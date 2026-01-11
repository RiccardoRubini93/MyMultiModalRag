# Task: Build Multimodal RAG Chat Interface (Docker + Vanilla JS)

## 1. Context & Objective
You are tasked with building a web-based chat interface and a containerized backend. The core logic for the RAG (Retrieval-Augmented Generation) system is currently located in the file `@multimodal_rag_test.py`.

You must refactor this logic into a web service and build a frontend user interface.

## 2. Technical Constraints (Strict)
* **Backend:** Python (FastAPI or Flask recommended).
* **Frontend:** Pure HTML, CSS, and Vanilla JavaScript.
    * **FORBIDDEN:** React, Vue, Angular, Node.js, Webpack, or any build steps.
    * The frontend must be served as static files from the Python backend or a simple Nginx container.
* **Deployment:** The entire application must be runnable via `docker-compose up`.

## 3. Functional Requirements

### A. Backend (API)
You need to modularize the logic inside `@multimodal_rag_test.py` so it can be served via a REST API.
**Required Endpoints:**
1.  `GET /api/documents`: Returns a list of available/indexed documents (filenames, IDs, metadata).
2.  `GET /api/documents/{doc_id}/preview`: Returns the content (text or image path) of a specific document for preview.
3.  `POST /api/chat`: Accepts a JSON payload `{ "message": "user query" }` and returns the RAG response.

### B. Frontend (UI)

The UI should look like a standard ChatGPT interface with a "Split View":
1.  **Left Sidebar:** A list of documents retrieved from the backend.
2.  **Main Chat Area:** A conversation history (User vs. AI) and an input box at the bottom.
3.  **Document Preview Modal/Panel:** When a user clicks a document in the sidebar, show a preview of that file (text or image).

## 4. Implementation Steps

### Step 1: Refactor Core Logic
* Take the code from `@multimodal_rag_test.py`.
* Create a class (e.g., `RAGEngine`) that initializes the index and exposes a method `query(user_input)` and `get_documents()`.
* Ensure environment variables (API keys, paths) are handled cleanly.

### Step 2: Create the API Server
* Create a `main.py` (or `app.py`).
* Implement the endpoints defined in Section 3A.
* Configure the server to serve `index.html` at the root path `/`.

### Step 3: Develop the Frontend
* **`index.html`**: Create the layout with a sidebar and chat window.
* **`style.css`**: Use modern CSS (Flexbox/Grid) to make it responsive. You may use a CDN link for a lightweight CSS framework (like Pico.css or Tailwind via CDN) if it helps speed, but custom CSS is fine.
* **`script.js`**:
    * On load: Fetch and render the document list.
    * On chat submit: Send `POST` to `/api/chat`, display a loading spinner, and append the response.
    * On document click: Fetch and display the preview.

### Step 4: Dockerization
Create the following configuration:

**`Dockerfile`**:
* Use an official Python slim image (e.g., `python:3.10-slim`).
* Install dependencies (`requirements.txt`).
* Copy source code and static assets.
* Expose the necessary port (e.g., 8000).
* Command to run the web server (e.g., `uvicorn` or `python app.py`).

**`docker-compose.yml`**:
* Service: `rag-backend`
* Build: `.`
* Ports: `"8000:8000"` (or similar).
* Environment: Pass any necessary API keys (OPENAI_API_KEY, etc.) or persistent volume mounts for the vector database.

## 5. Deliverables
1.  Updated Python project structure.
2.  `requirements.txt` file.
3.  `Dockerfile` and `docker-compose.yml`.
4.  `static/` folder containing the HTML/JS/CSS.