import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.api.v1 import (
    auth, chat, rag, documents, knowledge_graph, privacy, feedback, admin, health
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle handler."""
    # Ensure database schema is ready
    Base.metadata.create_all(bind=engine)
    if not str(engine.url).startswith("sqlite"):
        try:
            from sqlalchemy import text
            with engine.connect() as conn:
                conn.execute(text("ALTER TABLE legal_documents ALTER COLUMN amendment_status TYPE TEXT;"))
                conn.commit()
        except Exception:
            pass

    # Automatic initial seed check for production / Render deployments
    try:
        from app.models import DocumentTemplate, User
        from app.services.rag.vector_store import vector_store
        db = SessionLocal()
        try:
            template_count = db.query(DocumentTemplate).count()
            admin_user = db.query(User).filter(User.email == settings.FIRST_SUPERUSER_EMAIL).first()
            if template_count == 0 or not admin_user or vector_store.get_chunk_count() == 0:
                from scripts.ingest_corpus import (
                    seed_admin_user, seed_document_templates,
                    seed_legal_corpus_and_vector_store, seed_knowledge_graph
                )
                seed_admin_user(db)
                seed_document_templates(db)
                seed_legal_corpus_and_vector_store(db)
                seed_knowledge_graph(db)
        finally:
            db.close()
    except Exception as e:
        print(f"Startup initial seed check notice: {e}")

    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "Production-ready backend for LegalAI – AI-Driven Personalized Legal Assistance platform. "
        "Provides RAG-based Indian legal retrieval, draft document generation (DOCX/PDF), "
        "traceable statutory knowledge graph, GDPR-aligned privacy controls, and admin management."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS configuration supporting localhost, Vercel deployments, and custom production domains
cors_origins = settings.BACKEND_CORS_ORIGINS if isinstance(settings.BACKEND_CORS_ORIGINS, list) else [settings.BACKEND_CORS_ORIGINS]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=r"https:\/\/.*\.vercel\.app|https:\/\/.*\.onrender\.com|http:\/\/localhost:\d+|http:\/\/127\.0\.0\.1:\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API v1 Routers
app.include_router(health.router, prefix=settings.API_V1_STR)
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(chat.router, prefix=settings.API_V1_STR)
app.include_router(rag.router, prefix=settings.API_V1_STR)
app.include_router(documents.router, prefix=settings.API_V1_STR)
app.include_router(knowledge_graph.router, prefix=settings.API_V1_STR)
app.include_router(privacy.router, prefix=settings.API_V1_STR)
app.include_router(feedback.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "operational",
        "documentation": "/docs",
        "disclaimer": "Informational and educational assistance only. Not a substitute for a qualified lawyer."
    }
