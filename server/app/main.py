"""
Main FastAPI application.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.api import auth, videos, clips
from app.core.database import init_db
from app.core.config import DEBUG

# Conditionally import debug router
if DEBUG:
    from app.api import debug

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    logger.info("Starting up...")
    init_db()
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="剪拼 - PingPong Clip",
    description="AI-powered table tennis video clipping tool",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(videos.router, prefix="/api/videos", tags=["videos"])
app.include_router(clips.router, prefix="/api/clips", tags=["clips"])

# Debug router (only available in DEBUG mode)
if DEBUG:
    app.include_router(debug.router, prefix="/api/debug", tags=["debug"])


@app.get("/")
async def root():
    return {"message": "剪拼 API", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "ok"}
