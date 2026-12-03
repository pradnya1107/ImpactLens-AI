from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database.connection import (
    close_database,
    connect_database,
    is_database_ready,
)

from app.auth.routes import router as auth_router
from app.routes.admin import router as admin_router
from app.routes.analyst import router as analyst_router
from app.routes.viewer import router as viewer_router
from app.routes.research import router as research_router


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        if not connect_database():
            logger.warning("Application starting with database unavailable.")
        yield
    finally:
        close_database()


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered Research and Decision Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(analyst_router)
app.include_router(viewer_router)
app.include_router(research_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to ImpactLens AI Backend",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": settings.APP_NAME
    }


@app.get("/ready")
def readiness_check():
    if not is_database_ready():
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "database": "unavailable"
            }
        )

    return {
        "status": "ready",
        "database": "connected"
    }