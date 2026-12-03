from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import close_mongo_connection, connect_to_mongo, get_db, is_using_mock_db
from app.routes import auth, items, requests, reviews, uploads, users
from app.services.cloudinary_service import LOCAL_UPLOADS_DIR


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_db()
    yield
    close_mongo_connection()


app = FastAPI(
    title="BorrowBuddy API",
    description="Campus-based peer-to-peer item borrowing platform API",
    version="1.0.0",
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(items.router, prefix="/api")
app.include_router(requests.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(reviews.router, prefix="/api")
app.include_router(uploads.router, prefix="/api")

LOCAL_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(LOCAL_UPLOADS_DIR)), name="uploads")


@app.get("/api/health", tags=["Health"])
def health_check():
    """Verify API and database connectivity."""
    try:
        db = get_db()
        if is_using_mock_db():
            return {"status": "ok", "database": "connected (in-memory demo)"}
        db.command("ping")
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        return {"status": "degraded", "database": str(exc)}
