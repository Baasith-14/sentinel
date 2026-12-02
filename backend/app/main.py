from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import assessments, dashboard, datasets, health, knowledge_base
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.logging_config import configure_logging
from app.services.ml_classifier import ml_classifier
from app.services.seed_data import ensure_seed_data

logger = logging.getLogger("sentinel.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info("Starting %s v%s (%s)", settings.app_name, settings.app_version, settings.app_env)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_seed_data(db)
        ml_classifier.ensure_trained(db)
    finally:
        db.close()
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="SENTINEL API",
        description="Explainable Multi-Modal AI Framework for Detecting and Preventing Internship & Employment Scams",
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Admin-Key"],
    )

    @app.exception_handler(Exception)
    async def safe_global_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled error during request: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal analysis error occurred. Please check inputs or try again."},
        )

    api_prefix = "/api/v1"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(assessments.router, prefix=api_prefix)
    app.include_router(datasets.router, prefix=api_prefix)
    app.include_router(knowledge_base.router, prefix=api_prefix)
    app.include_router(dashboard.router, prefix=api_prefix)

    @app.get("/", tags=["Root"])
    def root_info():
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "status": "running",
            "docs_url": "/docs",
            "health_url": f"{api_prefix}/health",
            "frontend_dev_url": "http://localhost:5173",
        }

    return app


app = create_app()
