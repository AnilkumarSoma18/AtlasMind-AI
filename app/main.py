from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from app.ai.language.memory import get_memory_stats
from app.database.core import close_qdrant_client, get_active_db_mode, init_database
from app.models.user import Base
from app.routers import (
    agents_router,
    auth_router,
    decision_router,
    knowledge_router,
    language_router,
    memory_router,
    prediction_router,
    reasoning_router,
    speech_router,
    vision_router,
)
from utils.config_loader import get_setting


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_database(Base.metadata)
    yield
    close_qdrant_client()


app = FastAPI(
    title="AtlasMind AI API",
    description="Backend API for the Multimodal Cognitive Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS setup for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"message": "Welcome to AtlasMind AI API", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "database": get_active_db_mode()}


@app.get("/api/v1/system/status")
async def system_status():
    memory_stats = get_memory_stats()
    return {
        "status": "online",
        "database_mode": get_active_db_mode(),
        "groq_configured": bool(get_setting("GROQ_API_KEY")),
        "smtp_configured": bool(get_setting("SMTP_HOST") and get_setting("SMTP_USER")),
        "qdrant_collections": memory_stats["collections"],
        "vector_nodes": memory_stats["total_vectors"],
        "engines": [
            "Vision (YOLOv8)",
            "Language & RAG (Groq + Qdrant)",
            "Speech (Whisper v3)",
            "Knowledge Graph (spaCy)",
            "Predictive AI (Prophet + IsolationForest)",
            "Reasoning & Multi-Agent Coordinator",
            "Decision Intelligence",
        ],
    }


from app.services.email_service import test_smtp_connection


@app.post("/api/v1/system/test-smtp")
async def verify_smtp():
    try:
        test_smtp_connection()
        return {"status": "success", "message": "SMTP connection and login verified."}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


app.include_router(auth_router.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(vision_router.router, prefix="/api/v1/vision", tags=["Vision Engine"])
app.include_router(language_router.router, prefix="/api/v1/language", tags=["Language Engine"])
app.include_router(speech_router.router, prefix="/api/v1/speech", tags=["Speech Engine"])
app.include_router(memory_router.router, prefix="/api/v1/memory", tags=["Memory Engine"])
app.include_router(knowledge_router.router, prefix="/api/v1/knowledge", tags=["Knowledge Engine"])
app.include_router(prediction_router.router, prefix="/api/v1/prediction", tags=["Prediction Engine"])
app.include_router(reasoning_router.router, prefix="/api/v1/reasoning", tags=["Reasoning Engine"])
app.include_router(decision_router.router, prefix="/api/v1/decision", tags=["Decision Engine"])
app.include_router(agents_router.router, prefix="/api/v1/agents", tags=["Multi-Agent Coordinator"])

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
