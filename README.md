# AtlasMind AI — Unified Multimodal Cognitive Platform

**AtlasMind AI** is a full-stack Multimodal Cognitive Intelligence Platform built with **FastAPI** and **Streamlit**. It unifies Computer Vision, Retrieval-Augmented Generation (RAG), Speech-to-Text translation, Knowledge Graph extraction, Time-Series Forecasting, Multi-Step Reasoning, and Multi-Agent Orchestration inside one secure platform.

---

## Key Capabilities

- **Authentication & Security:** `bcrypt` password hashing, stateless JWT access tokens (`/api/v1/auth/me`), and SMTP-backed 6-digit password reset & username recovery.
- **Vision Intelligence:** Real-time image, live camera, and video frame object detection powered by **YOLOv8n** (`ultralytics`, OpenCV).
- **Language & RAG Memory Engine:** PDF/TXT semantic chunking with **SentenceTransformers** (`all-MiniLM-L6-v2`), **Qdrant** vector search, and **Groq Llama 3** (`llama-3.1-8b-instant`) grounded Q&A and summarization (with local Transformers fallback).
- **Speech Intelligence:** Multilingual audio transcription and pure-English normalization via **Groq Whisper Large-v3** + **Llama 3**.
- **Knowledge Graph Engine:** Named entity recognition and dependency-tree relation extraction using **spaCy**, rendered interactively with **streamlit-agraph** (plus optional **Neo4j** persistence).
- **Predictive Intelligence:** Time-series forecasting using **Prophet** (with linear-regression fallback) and statistical anomaly detection via **Isolation Forest** (`scikit-learn`).
- **Decision & Multi-Agent Coordinator:** Operational stress-index policy advisor and unified multi-agent orchestration across Memory, Knowledge, Reasoning, and Decision engines.
- **Resilient Database Layer:** Supports PostgreSQL (`asyncpg`) with automatic fallback to local SQLite (`aiosqlite`) when offline.

---

## Project Architecture

```text
AtlasMind AI/
├── app/
│   ├── main.py                  # FastAPI entrypoint, lifespan, system status
│   ├── authentication/          # JWT & bcrypt security helpers
│   ├── components/              # Modular Streamlit auth portal UI
│   ├── database/                # Resilient SQL/Neo4j/Qdrant connectors
│   ├── models/ & schemas/       # SQLAlchemy & Pydantic models
│   ├── routers/                 # REST endpoints (/api/v1/*)
│   ├── services/                # SMTP email service
│   └── ai/                      # Vision, Language, Speech, Knowledge,
│                                # Memory, Prediction, Reasoning, Decision, Agents
├── utils/                       # Shared configuration loader
├── tests/                       # Automated API & integration tests
├── streamlit_app.py             # Cyber-Glass Streamlit dashboard
├── config.example.json          # Sample runtime config template
├── .env.example                 # Sample environment variables
├── docker-compose.yml           # Optional Postgres, Neo4j, Qdrant, Redis
└── requirements.txt             # Python dependencies
```

---

## Quick Start (Local)

1. **Clone & Enter Repository**
   ```bash
   git clone https://github.com/AnilkumarSoma18/AtlasMind-AI.git
   cd AtlasMind-AI
   ```

2. **Create Virtual Environment & Install Dependencies**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python -m spacy download en_core_web_sm
   ```

3. **Configure Keys**
   Copy `config.example.json` to `config.json` (or `.env.example` to `.env`) and add your `GROQ_API_KEY` (and optional `POSTGRES_URL` / SMTP settings). Leaving `POSTGRES_URL` blank automatically uses local SQLite (`atlasmind.db`).

4. **Run Backend (Terminal 1)**
   ```powershell
   .\venv\Scripts\Activate.ps1
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

5. **Run Frontend (Terminal 2)**
   ```powershell
   .\venv\Scripts\Activate.ps1
   streamlit run streamlit_app.py
   ```

6. **Run Tests**
   ```powershell
   pytest -v
   ```
