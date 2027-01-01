import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, chatbot, tasks, users
from app.core.config import get_settings
from app.db.base import Base
from app.db.seed import seed_database
from app.db.session import SessionLocal, engine

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Ensure database tables exist and initial seed data is loaded on startup."""
    try:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed_database(db)
    except Exception as exc:
        logger.warning("Startup DB initialization skipped or failed: %s", exc)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Simple Task Management API with JWT Auth, PostgreSQL, and AI Chatbot.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(tasks.router)
app.include_router(chatbot.router)


@app.get("/health", tags=["Health"], summary="Health check endpoint")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": settings.APP_NAME}
