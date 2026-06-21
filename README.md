# 🌿 LifeBuddy: AI-Powered CBT Sanctuary & Wellness Companion

**LifeBuddy** is a comprehensive, production-ready wellness companion and Cognitive Behavioral Therapy (CBT) assistant. It features a modern, responsive React interface and a FastAPI RAG (Retrieval-Augmented Generation) backend. By bridging structured mood tracking with a Gemini-powered conversational agent grounded in clinical CBT guides, LifeBuddy offers users a private, evidence-based sanctuary for self-reflection and mental wellness.

---

## 🏗️ System Architecture

The monorepo is structured as a client-server architecture:
1. **Frontend SPA:** Built with React 19, TypeScript, and Vite, featuring rich animations via `motion/react` and layout utilities.
2. **Backend API:** An asynchronous FastAPI server providing token-based authentication, user profile management, session logging, and custom analytics.
3. **AI & RAG Pipeline:** Context-aware prompt construction using local vector search (ChromaDB + sentence-transformers) to pull clinical knowledge, routed via Google Gemini models.

```mermaid
graph TD
    %% User Interactions
    User["User / Client Browser"] <-->|Interactive Web Interface| ReactApp["React App / Vite"]

    %% Frontend Components
    subgraph Frontend ["Frontend - SPA"]
        ReactApp -->|Authentication| AuthService["apiService: Auth / Token"]
        ReactApp -->|Structured logs / checks| QuizService["apiService: Daily / Weekly Quiz"]
        ReactApp -->|Personalized Therapy Chat| ChatService["apiService: CBT Chat"]
        ReactApp -->|Discovery / Guidance| YouTubeService["youtubeService: YouTube API"]
    end

    %% Backend Services
    subgraph Backend ["Backend - FastAPI"]
        AuthService & QuizService & ChatService & YouTubeService <-->|JSON API via HTTPS| FastAPI["FastAPI Server"]
        
        FastAPI <-->|Session / Profiles / History| SQLite[("SQLite Database")]
        
        %% RAG pipeline
        FastAPI -->|Query context| RAG["RAG Retrieval Engine"]
        RAG -->|Encode Query| Embedder["SentenceTransformer (all-MiniLM-L6-v2)"]
        Embedder -->|Similarity Search| ChromaDB[("Chroma Vector DB")]
        
        %% LLM Orchestration
        FastAPI <-->|Construct Prompt| Gemini["Google Gemini API"]
        Gemini <-->|gemini-2.5-flash-lite| TherResponse["Therapist Dialogue"]
        Gemini <-->|gemini-2.5-flash| StructuredInsights["Structured JSON Summary"]
    end

    %% Ingestion pipeline
    subgraph Ingestion ["Ingestion Pipeline"]
        PDFs["CBT Manual PDFs"] -->|Split / Chunk| Loader["LangChain PDF Loader"]
        Loader -->|Generate Embeddings| IngestEmbedder["SentenceTransformer"]
        IngestEmbedder -->|Add Embeddings| ChromaDB
    end

    %% Styling
    classDef default fill:#f9f9f9,stroke:#333,stroke-width:1px;
    classDef database fill:#e6f2ff,stroke:#0066cc,stroke-width:2px;
    classDef ai fill:#f2e6ff,stroke:#6600cc,stroke-width:2px;
    classDef client fill:#eafaf1,stroke:#2ecc71,stroke-width:2px;
    
    class SQLite,ChromaDB database;
    class Gemini,Embedder,IngestEmbedder ai;
    class User,ReactApp client;
```

---

## 🌟 Core Features

- **💬 AI CBT Therapist Chat:** Contextually-grounded, private conversational therapy using the Google GenAI SDK (`gemini-2.5-flash-lite`). It guides users through thought reframing, cognitive distortions recognition, and mindfulness.
- **📚 Retrieval-Augmented Generation (RAG):** Automatically searches local ChromaDB vector databases populated with actual CBT manuals to ground therapist dialogue in clinically sound exercises.
- **📊 Daily Behavioral Check-ins:** Interactive sliders measuring physical energy, mood, sleep, stress, and presence, mapping results directly into user wellness curves.
- **🩺 Weekly Clinical Scans:** Integrates standard clinical diagnostics: **PHQ-9** (Depression) and **GAD-7** (Anxiety) self-assessments to adapt AI therapy prompts based on user severity metrics.
- **🔥 Gamified Habits & Achievements:** Interactive streak system and unlocked badge library (Zen Master, First Steps, Night Owl) that updates in real-time based on database activity.
- **📺 Resource Discovery:** Fetches and filters relevant mental wellness video materials via YouTube API integration tailored to user-defined concerns (e.g., Sleep Hygiene, Stress Management).
- **🔒 Private Session Management:** Secure user registration, PBKDF2 hashing, and token-based state synchronization.

---

## 💻 Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS v4, Lucide Icons, `motion/react` |
| **Backend** | Python 3.13, FastAPI, Uvicorn, LangChain, PyPDF, Pydantic |
| **Database & Search** | SQLite (Relational), ChromaDB (Vector DB), Sentence Transformers (`all-MiniLM-L6-v2`) |
| **AI Orchestration** | Google Gemini API (`gemini-2.5-flash-lite` & `gemini-2.5-flash`) |
| **DevOps & Tooling** | Docker (Multi-stage build), Git LFS, `uv` Package Manager |

---

## 📂 Project Structure

```text
Daily-Serenity/
├── .gitattributes          # Git LFS configurations for binary assets (e.g. PDFs)
├── .gitignore              # Clean rules for OS, cache, build dirs, databases & secrets
├── Dockerfile              # Production multi-stage build (React compile -> Python FastAPI container)
├── README.md               # Main project overview & documentation (This file)
├── index.html              # HTML shell for React application
├── metadata.json           # Application details
├── package.json            # Vite, React, and tailwind dependency definitions
├── tsconfig.json           # TypeScript configuration
├── vite.config.ts          # Vite compiler settings (Tailwind build, API proxy setup)
├── src/                    # Frontend SPA source code
│   ├── main.tsx            # React application mount point
│   ├── App.tsx             # Main dashboard, UI screens, and router logic
│   ├── constants.ts        # Quiz questions, scoring scales, and system presets
│   ├── types.ts            # Core interfaces for UserState, Badges, and APIs
│   ├── index.css           # Global custom typography and signature CSS gradients
│   └── services/           
│       ├── apiService.ts   # Client wrapper for auth, profile, and backend communication
│       └── youtubeService.ts # Client wrapper for query-specific YouTube results
└── cbt-rag-service/        # Backend Python FastAPI application source code
    ├── README.md           # Backend-specific architecture & startup instructions
    ├── main.py             # FastAPI App router, authentication, and HTTP endpoints
    ├── db.py               # SQLite schema generation, user DAO, and security helper functions
    ├── gemini.py           # GenAI wrapper for chat prompts and automatic clinical JSON summary extraction
    ├── rag.py              # ChromaDB vector query and text similarity matches
    ├── ingest.py           # LangChain splitters and document embedder utility
    ├── requirements.txt    # Python packages
    ├── pyproject.toml      # Build configs
    ├── uv.lock             # Python package lock file
    └── knowledge_base/     # Clinically verified therapy docs (.pdf managed by LFS)
```

---

## 🚀 Getting Started

### 📋 Prerequisites
- **Node.js** (v22+)
- **Python** (3.13+)
- **uv** (Recommended python tool: `pip install uv`)

### 🔑 Environment Variables
Create a `.env` file in **both** the project root and `cbt-rag-service/` directories:
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
YOUTUBE_API_KEY=your_google_youtube_api_v3_key_here
```

### 1. Ingest CBT Documents (RAG Setup)
Navigate to the backend folder, install dependencies, and build the vector database:
```bash
cd cbt-rag-service
uv pip install -r requirements.txt
uv run ingest.py
```
This parses the clinical guides inside `knowledge_base/` and initializes ChromaDB in `./chroma_store`.

### 2. Run the FastAPI Backend
Start the server in reload mode:
```bash
uv run uvicorn main:app --reload
```
The API is now running locally on `http://127.0.0.1:8000` (docs available at `/docs`).

### 3. Run the Frontend App
Open a new terminal window at the project root, install package dependencies, and start Vite:
```bash
npm install
npm run dev
```
Open `http://localhost:5173` in your browser. All requests to `/api/*` will automatically proxy to your local FastAPI backend.

---

## 🐳 Docker Deployment (Unified Build)

The project includes a multi-stage `Dockerfile` that bundles the React client into FastAPI static directories, creating a single, deployment-ready container.

1. **Build the image:**
   ```bash
   docker build -t lifebuddy:latest .
   ```
2. **Run the container:**
   ```bash
   docker run -p 8080:8080 -e GEMINI_API_KEY="your-key" -e YOUTUBE_API_KEY="your-key" lifebuddy:latest
   ```
   Access the full unified application directly at `http://localhost:8080`.

---

## 📜 License & Acknowledgments
- Vector embeddings computed using `sentence-transformers/all-MiniLM-L6-v2`.
- Generative Cognitive Behavioral Dialogue powered by Google Gemini Models.
- CBT worksheets and therapists guide retrieved from clinical open-access repositories.
