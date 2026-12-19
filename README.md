# ⚡ TalentIQ Pro — AI Resume Screening Agent

An end-to-end AI talent intelligence and resume screening platform built with **FastAPI**, **Streamlit**, **LangGraph**, **Groq**, **Ollama**, **ChromaDB**, **PostgreSQL**, and **Docker**. It automates resume-to-JD evaluation, match scoring, tailored interview kit generation, upskilling roadmaps, candidate comparison, and semantic RAG talent search.

---

## 📌 Overview

TalentIQ Pro analyzes candidate PDF resumes against target Job Description (JD) PDFs using a 4-node **LangGraph** workflow. Before calling any LLM, it applies page limits, whitespace normalization, regex-based appendix/interview-guide stripping, and word/token budgeting so large multi-page PDFs (including 1.45 MB / 187-page JDs) evaluate cleanly without hitting API payload or rate limits.

Uploaded documents are persisted in **PostgreSQL** via SQLAlchemy and indexed as dense vector embeddings in **ChromaDB** using a local ONNX model (`all-MiniLM-L6-v2`, 384-dim) by default—requiring zero external embedding servers.

---

## ✨ Features

- **Dual-Document Preprocessing & Token Budgeting** (`services/pdf_reader.py`)
  - Extracts up to 15 pages per PDF (`pypdf`) and normalizes whitespace/newlines.
  - Strips extraneous JD sections (e.g., interview question guides, appendices) via regex markers and enforces word limits (1,500 words for resumes, 1,200 words for JDs).
  - Measures raw vs. evaluated tokens using `tiktoken` (`cl100k_base`) with a word-ratio fallback.
- **4-Agent LangGraph Orchestration** (`agents/planner.py`)
  - `Parser Agent`: Compresses both resume and JD into concise summaries (≤ 300 words each).
  - `Scorer Agent`: Returns structured JSON (`match_percentage`, `strengths`, `missing_skills`, `recommendations`) with a 3-tier defensive parser (direct JSON → truncated-JSON auto-close → regex fallback).
  - `Interviewer Agent`: Generates 5 technical, 3 HR/behavioral, and 2 project-based questions.
  - `Roadmap Agent`: Builds a 5-part personalized learning and career acceleration plan from identified gaps.
- **Multi-Provider LLM & Rate-Limit Resilience** (`services/llm.py`)
  - Supports **Groq** cloud inference (default) and local **Ollama** offline inference via `LLM_PROVIDER`.
  - Automatic retry with linear backoff (`3s`, `6s`) on Groq `RateLimitError` / TPM `APIError`.
  - Optional automatic fallback from Groq to Ollama via `FALLBACK_TO_OLLAMA=true`.
- **Dual Persistence & Self-Healing Vector Store** (`services/database.py`, `services/vector_store.py`)
  - Stores structured candidate evaluations and raw preprocessed text in **PostgreSQL**.
  - Indexes resumes (`resume_embeddings`) and JDs (`jd_embeddings`) in persistent **ChromaDB** (`chroma_db/`).
  - Background daemon sync on API startup + manual `POST /sync-embeddings` endpoint.
  - Automatic collection rebuild on embedding-dimension mismatch when switching embedding providers.
- **Semantic Talent Search (RAG)** (`services/rag.py`)
  - Natural-language candidate queries retrieve the top-3 semantically similar resumes via dense vector search and synthesize a grounded ranked report (`Rank 1–3`).
- **6-View Streamlit Dashboard** (`app.py`)
  - `Overview & Hub`, `Screening Studio` (with live telemetry & `.md` report export), `Candidate Comparison`, `Semantic Talent Search`, `Candidate Directory` (filter by keyword/min score), and `System Diagnostics`.
  - Built-in `@st.cache_data(ttl=10)` caching for telemetry/history with automatic invalidation on updates.
- **Dockerized Deployment** (`dockerfile`, `docker-compose.yml`)
  - 3-service Compose stack (`postgres`, `api`, `frontend`) with healthchecks, persistent volumes, and build-time ONNX model pre-warming.

---

## 🏗️ Architecture

![Architecture](docs/architecture.png)

```mermaid
flowchart LR
    subgraph Client ["Frontend"]
        UI["Streamlit Dashboard (app.py :8501)"]
    end

    subgraph API ["FastAPI Gateway (api/main.py :8000)"]
        ROUTES["/analyze | /search | /sync-embeddings\n/resumes | /stats | /health"]
        STARTUP["Startup Hook\ninit_db() + daemon sync thread"]
    end

    subgraph Prep ["Ingestion & Token Budgeting"]
        PDF["pypdf (max 15 pages)\nclean_text + regex cutoff\n1500w Resume / 1200w JD\ntiktoken estimate_tokens()"]
    end

    subgraph Agents ["LangGraph Pipeline (agents/planner.py)"]
        P["1. parser_node\n(Summary <= 300w)"] --> S["2. scorer_node\n(JSON + 3-tier fallback)"]
        S --> I["3. interview_node\n(5 Tech / 3 HR / 2 Project)"]
        I --> R["4. roadmap_node\n(5-part Upskilling Plan)"]
    end

    subgraph LLM ["Unified LLM Router (services/llm.py)"]
        GROQ["Groq API (retries=3)"]
        OLLAMA["Local Ollama (optional / fallback)"]
    end

    subgraph Storage ["Dual Storage"]
        PG[("PostgreSQL :5432\ntable: resumes")]
        CHROMA[("ChromaDB (chroma_db/)\nresume_embeddings & jd_embeddings")]
        EMB["embeddings.py\nONNX all-MiniLM-L6-v2 (384-dim)\nor Ollama nomic-embed-text"]
    end

    UI -->|HTTP| ROUTES
    ROUTES --> PDF
    PDF --> PG
    PDF --> EMB --> CHROMA
    PG --> P
    R --> PG
    P & S & I & R --> GROQ
    GROQ -.->|FALLBACK_TO_OLLAMA| OLLAMA
    ROUTES -->|/search RAG| CHROMA
    CHROMA -->|Top-3 Docs| GROQ
```

---

## ⚙️ Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Language & Runtime** | Python 3.13 |
| **Frontend** | Streamlit `1.60.0`, Requests `2.34.2` |
| **Backend API** | FastAPI `0.141.1`, Uvicorn `0.52.0`, Pydantic `2.13.4`, `python-multipart` |
| **Agent Orchestration** | LangGraph `1.2.10` (`StateGraph`) |
| **LLMs** | Groq SDK `0.37.1`, Ollama (local HTTP client) |
| **Embeddings** | ChromaDB ONNX `all-MiniLM-L6-v2` (384-dim, `onnxruntime 1.28.0`) or Ollama `nomic-embed-text` |
| **PDF & Tokenization** | `pypdf 6.14.2`, `tiktoken 0.13.0` (`cl100k_base`) |
| **Databases** | PostgreSQL `16` (SQLAlchemy `2.0.51`, `psycopg2-binary 2.9.12`), ChromaDB `1.5.9` |
| **Config & DevOps** | `python-dotenv 1.2.2`, Docker, Docker Compose |

---

## 📂 Project Structure

```text
AI_Resume_Screening_Agent/
├── agents/
│   ├── planner.py                    # LangGraph ResumeState & 4-node StateGraph pipeline
│   ├── parser.py                     # Resume & JD compact extraction agent
│   ├── scorer.py                     # JSON match scorer with 3-tier recovery parser
│   ├── interviewer.py                # Technical, HR & project interview kit agent
│   └── roadmap.py                    # Personalized learning roadmap agent
├── api/
│   └── main.py                       # FastAPI app, startup hook & REST endpoints
├── database/
│   └── create_tables.py              # Standalone DB table creation script
├── docs/
│   ├── architecture.md               # Mermaid architecture diagram
│   └── architecture.png              # Visual architecture diagram
├── models/
│   └── schemas.py                    # SQLAlchemy ORM model (Resume -> resumes table)
├── services/
│   ├── database.py                   # PostgreSQL engine, SessionLocal & CRUD helpers
│   ├── embeddings.py                 # Dual-provider embeddings (ONNX / Ollama)
│   ├── llm.py                        # Groq / Ollama router, retries & fallback
│   ├── pdf_reader.py                 # Upload saver, pypdf extractor, cleaners & tiktoken
│   ├── rag.py                        # Top-3 semantic retrieval & LLM ranking prompt
│   └── vector_store.py               # ChromaDB PersistentClient, upsert recovery & sync
├── tests/
│   ├── test_pipeline.py              # End-to-end pipeline, DB, RAG & API tests
│   └── test_large_document_pipeline.py # Large multi-page PDF token-reduction tests
├── uploads/                          # Uploaded PDF resumes and job descriptions
├── app.py                            # 6-view Streamlit frontend (TalentIQ Pro)
├── config.py                         # Frontend API_URL configuration
├── dockerfile                        # Python 3.13 image with ONNX model pre-caching
├── docker-compose.yml                # postgres + api + frontend stack
├── requirements.txt                  # Pinned Python dependencies
├── .env.example                      # Sample environment configuration
└── README.md
```

---

## 🔧 Environment Variables

Copy `.env.example` to `.env` and configure the values below:

| Variable | Default (in code) | Purpose |
| :--- | :--- | :--- |
| `API_URL` | Render backend URL (`http://127.0.0.1:8000` in `.env.example`) | Base URL used by Streamlit (`config.py`) to reach FastAPI |
| `LLM_PROVIDER` | `groq` | Inference provider: `groq` or `ollama` |
| `GROQ_API_KEY` | *(required for Groq)* | API key for Groq cloud inference |
| `MODEL_NAME` | `openai/gpt-oss-120b` (`llama-3.3-70b-versatile` in `.env.example`) | Groq model identifier |
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Local Ollama server URL |
| `OLLAMA_MODEL` | `llama3.2` | Local Ollama model name |
| `FALLBACK_TO_OLLAMA` | `false` | Set `true` to fall back to Ollama if Groq fails |
| `EMBEDDING_PROVIDER` | `onnx` | `onnx` (`all-MiniLM-L6-v2`) or `ollama` (`nomic-embed-text`) |
| `DATABASE_URL` | *(optional)* | Full Postgres connection string (overrides `DB_*`; auto-normalizes `postgres://` and `postgresql://`) |
| `DB_HOST` | `localhost` | PostgreSQL host (falls back to `localhost` if `postgres` DNS fails locally) |
| `DB_PORT` | `5432` | PostgreSQL port |
| `DB_NAME` | `resume_agent` | PostgreSQL database name |
| `DB_USER` | `postgres` | PostgreSQL username |
| `DB_PASSWORD` | `gtpostgresql` | PostgreSQL password |

---

## 🚀 Local Installation & Running

### 1. Clone & Install Dependencies

```bash
git clone <repository-url>
cd AI_Resume_Screening_Agent

python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment

Create `.env` from `.env.example` and ensure PostgreSQL is running locally (and set `API_URL=http://127.0.0.1:8000`).

*(Optional)* Initialize database tables manually—FastAPI also runs `init_db()` automatically on startup:

```bash
python database/create_tables.py
```

### 3. Start Backend & Frontend

Terminal 1 — **FastAPI Backend**:

```bash
uvicorn api.main:app --reload --port 8000
```

- Swagger UI: `http://127.0.0.1:8000/docs`

Terminal 2 — **Streamlit Frontend**:

```bash
streamlit run app.py
```

- Web UI: `http://localhost:8501`

---

## 🐳 Docker Setup

Build and start the full stack (`postgres`, `api`, `frontend`):

```bash
docker compose build
docker compose up -d
```

| Service | Container | Host URL / Port | Persistent Volume |
| :--- | :--- | :--- | :--- |
| PostgreSQL 16 | `resume-postgres` | `localhost:5433` → `5432` | `postgres_data` |
| FastAPI API | `resume-api` | `http://localhost:8000` | `chroma_data`, `upload_data` |
| Streamlit UI | `resume-frontend` | `http://localhost:8501` | — |

The Dockerfile pre-warms ChromaDB's ONNX embedding model during image build (`DefaultEmbeddingFunction()(['warmup'])`) to avoid runtime downloads.

---

## 🔥 FastAPI Endpoints

| Method | Endpoint | Input | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | — | Root welcome message confirming API is running |
| `GET` | `/health` | — | Health check (`{"status": "healthy"}`) |
| `GET` | `/stats` | — | Live PostgreSQL candidate count, ChromaDB vector count, active LLM & embedding model |
| `GET` | `/resumes` | — | Lists all evaluated candidate records ordered newest first (`created_at DESC, id DESC`) |
| `POST` | `/analyze` | Multipart PDFs: `resume`, `jd` | Preprocesses PDFs, persists to PostgreSQL & ChromaDB, runs 4-agent LangGraph pipeline, returns `analysis`, `interview_questions`, `learning_roadmap`, and `telemetry` (including `token_evaluation`) |
| `POST` | `/search` | JSON: `{"query": "..."}` (`SearchRequest`) | Runs ChromaDB top-3 semantic search + LLM ranking via `answer_with_rag()` |
| `POST` | `/sync-embeddings` | — | Syncs any unindexed PostgreSQL resumes/JDs into ChromaDB |

Interactive Swagger docs: `http://127.0.0.1:8000/docs`

---

## 🖥️ Streamlit Dashboard Views

1. **Overview & Hub** — Live KPIs, platform capabilities, and LangGraph workflow diagram.
2. **Screening Studio** — Upload resume & JD PDFs, trigger `/analyze`, inspect match verdict banner, telemetry metrics, competency cards, interview kit, learning roadmap, raw JSON, and download a Markdown assessment report.
3. **Candidate Comparison** — Side-by-side comparison of any two evaluated candidates from PostgreSQL.
4. **Semantic Talent Search** — Natural-language RAG query interface over indexed resumes.
5. **Candidate Directory** — Searchable, score-filtered history of all evaluated candidates.
6. **System Diagnostics** — Backend connection check, `/health` ping, manual `/sync-embeddings` trigger, and environment checklist.

---

## 🧪 Testing

Two `unittest` integration suites are included (requiring a running DB/LLM configuration and sample PDFs in `uploads/`):

```bash
python -m unittest tests/test_pipeline.py
python -m unittest tests/test_large_document_pipeline.py
```

---

## 📈 Future Improvements

- **RAG Accuracy:** Add similarity distance threshold filtering, metadata `where` filters, BM25 + vector hybrid search (RRF), cross-encoder reranking, and candidate ID attribution in RAG context prompts.
- **Chunking & Context:** Introduce section-aware chunking for very long resumes/portfolios instead of word-count truncation.
- **Concurrency & Caching:** Move blocking I/O in `async def` routes to threadpools / async clients, switch SQLAlchemy sessions to FastAPI `Depends(get_db)`, run independent LangGraph nodes (`parser` pair, `interviewer`/`roadmap`) in parallel, and cache parsed JDs by content hash.
- **Production Hardening:** Replace deprecated `@app.on_event("startup")` with `lifespan`, add authentication/multi-user support, Alembic migrations, Celery background jobs, PDF report export, and CI/CD pipelines.

---

## 👨‍💻 Author

**Gautam Gupta**
Information Technology Engineer

- **GitHub:** https://github.com/GTGautam16
- **LinkedIn:** https://linkedin.com/in/gautam-gupta-it
- **Backend API (Render):** https://ai-resume-screening-agent-api.onrender.com/docs
- **Frontend UI (Streamlit):** https://ai-resume-screening-agent-6nlmnxqb8o7vovrwstun2u.streamlit.app/
