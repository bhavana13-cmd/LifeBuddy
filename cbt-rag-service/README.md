# LifeBuddy CBT RAG Service

This directory houses the backend engine for **LifeBuddy**, a secure, privacy-first Cognitive Behavioral Therapy (CBT) conversational agent and mental wellness assistant. It is built as a Python FastAPI application integrating Retrieval-Augmented Generation (RAG) to ensure clinical grounding.

---

## 🛠️ Key Technologies
- **Framework:** [FastAPI](https://fastapi.tiangolo.com/) (Asynchronous, High-performance)
- **AI Orchestration:** Google GenAI SDK (utilizing `gemini-2.5-flash-lite` for therapist responses and `gemini-2.5-flash` for automated structured JSON insights)
- **Vector Search (RAG):** [ChromaDB](https://www.trychroma.com/) with Sentence Transformers (`all-MiniLM-L6-v2`) for local embedding storage and search
- **Database:** SQLite (efficient local persistence of sessions, encrypted authentication, journaling progress, and user stats)
- **PDF Extraction:** LangChain & PyPDF for preprocessing raw CBT manuals and worksheets

---

## 📂 Core Module Overview

- [main.py](file:///c:/Users/kakki/Downloads/Daily-Serenity-main/Daily-Serenity-main/cbt-rag-service/main.py)  
  FastAPI endpoint definitions. Includes path mappings for user authentication, profile updates, CBT therapeutic chats, video suggestions, daily/weekly assessment storage, and serves the production-ready React assets in unified builds.
  
- [db.py](file:///c:/Users/kakki/Downloads/Daily-Serenity-main/Daily-Serenity-main/cbt-rag-service/db.py)  
  SQLite schema management and database access object (DAO) methods. Encapsulates session validation, user registration with PBKDF2 password hashing, and user achievements/streak tracking logic.

- [rag.py](file:///c:/Users/kakki/Downloads/Daily-Serenity-main/Daily-Serenity-main/cbt-rag-service/rag.py)  
  Implements query expansion and retrieves the most contextually relevant CBT techniques (e.g., mindfulness guides, sleep worksheets) by querying the Chroma vector database.

- [gemini.py](file:///c:/Users/kakki/Downloads/Daily-Serenity-main/Daily-Serenity-main/cbt-rag-service/gemini.py)  
  Orchestrates dual-model prompting:
  1. A conversational request to `gemini-2.5-flash-lite` configured with a strict Cognitive Behavioral Therapist persona.
  2. A secondary structural request to `gemini-2.5-flash` to parse the dialog and update the user's clinical summary and emotional tag mapping in clean JSON format.

- [ingest.py](file:///c:/Users/kakki/Downloads/Daily-Serenity-main/Daily-Serenity-main/cbt-rag-service/ingest.py)  
  One-time utility script to parse clinical pdf manuals in [knowledge_base](file:///c:/Users/kakki/Downloads/Daily-Serenity-main/Daily-Serenity-main/cbt-rag-service/knowledge_base), split contents into 500-character chunks with overlaps, compute vector embeddings, and populate ChromaDB.

---

## 🚀 Setup & Execution

### Prerequisites
Make sure Python 3.13+ and [uv](https://github.com/astral-sh/uv) (fast Python package installer) are installed.

1. **Install Python dependencies:**
   ```bash
   uv pip install -r requirements.txt
   ```
2. **Ingest the CBT Knowledge Base:**
   Ensure your clinical guides (.pdf) are in `knowledge_base/` and run:
   ```bash
   uv run ingest.py
   ```
3. **Configure Environment Secrets:**
   Create a `.env` file in this directory:
   ```env
   GEMINI_API_KEY=your_google_gemini_api_key_here
   YOUTUBE_API_KEY=your_google_youtube_api_v3_key_here
   ALLOWED_ORIGIN=*
   ```
4. **Launch the FastAPI Server:**
   ```bash
   uv run uvicorn main:app --reload
   ```
   The backend will be available at `http://127.0.0.1:8000`. You can inspect the Swagger API documentation directly at `http://127.0.0.1:8000/docs`.
