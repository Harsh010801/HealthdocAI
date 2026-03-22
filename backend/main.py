#!/usr/bin/env python3
"""
main.py - Main FastAPI application with router integration
Integrates classification and dashboard endpoints with frontend serving
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pathlib import Path
from loguru import logger

# Import routers
from routers import classify, dashboard

# Import database initialization
from database import init_db, seed_demo_data

# Import classifier singleton
from classifier import get_classifier


# ─────────────────────────────────────────────────────────────
#  Lifespan context manager
# ─────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize resources on startup, cleanup on shutdown."""
    logger.info("🚀 Starting application...")

    # Initialize database
    logger.info("📊 Initializing database...")
    init_db()

    # Seed demo data if database is empty
    logger.info("🌱 Seeding demo data...")
    seed_demo_data()

    # Pre-load classifier (ensures model is ready)
    logger.info("🤖 Loading classifier model...")
    try:
        classifier = get_classifier()
        logger.success(f"✅ Classifier loaded in {classifier.mode} mode")
    except Exception as e:
        logger.error(f"❌ Failed to load classifier: {e}")
        raise

    logger.success("✅ Application startup complete!")

    yield

    # Cleanup on shutdown
    logger.info("👋 Shutting down application...")


# ─────────────────────────────────────────────────────────────
#  FastAPI app instance
# ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="AI-Driven Public Health Program Classifier",
    description="Intelligent classification system for Indian government health documents using NLP",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)


# ─────────────────────────────────────────────────────────────
#  CORS middleware
# ─────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────
#  Include routers
# ─────────────────────────────────────────────────────────────
app.include_router(classify.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")


# ─────────────────────────────────────────────────────────────
#  Root endpoints
# ─────────────────────────────────────────────────────────────
@app.get("/")
async def root():
    """Root endpoint - redirect to dashboard."""
    return RedirectResponse(url="/dashboard/index.html")


@app.get("/api")
async def api_info():
    """API information endpoint."""
    return {
        "name": "AI-Driven Public Health Program Classifier API",
        "version": "2.0.0",
        "status": "running",
        "endpoints": {
            "classify_text": "/api/classify/text",
            "classify_document": "/api/classify/document",
            "dashboard_stats": "/api/dashboard/stats",
            "classification_history": "/api/dashboard/history",
            "label_distribution": "/api/dashboard/distribution",
            "documentation": "/api/docs",
        },
        "features": [
            "Multi-mode classification (fine-tuned, zero-shot, keyword)",
            "PDF and text document processing",
            "Hierarchical health program taxonomy",
            "Real-time dashboard analytics",
            "Classification history tracking",
        ]
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "service": "health-classifier-api",
        "version": "2.0.0"
    }


# ─────────────────────────────────────────────────────────────
#  Static files (Frontend)
# ─────────────────────────────────────────────────────────────
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount(
        "/dashboard",
        StaticFiles(directory=str(frontend_dir), html=True),
        name="dashboard"
    )
    logger.info(f"📱 Frontend mounted at /dashboard from {frontend_dir}")
else:
    logger.warning(f"⚠️  Frontend directory not found: {frontend_dir}")


# ─────────────────────────────────────────────────────────────
#  Entry point for uvicorn
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )
