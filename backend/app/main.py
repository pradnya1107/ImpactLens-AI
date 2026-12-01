from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database.connection import connect_database, close_database

from app.auth.routes import router as auth_router
from app.routes.admin import router as admin_router
from app.routes.analyst import router as analyst_router
from app.routes.viewer import router as viewer_router
from app.routes.research import router as research_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    connect_database()
    yield
    close_database()


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered Research and Decision Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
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