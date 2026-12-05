import certifi
import mongomock
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

from app.config import get_settings

_client: MongoClient | mongomock.MongoClient | None = None
_db: Database | None = None
_using_mock: bool = False


def ensure_indexes(db: Database) -> None:
    """Create indexes for fast lookups and data integrity."""
    db.users.create_index("email", unique=True)
    db.users.create_index("registration_number", sparse=True)
    db.email_otps.create_index("email", unique=True)
    db.email_otps.create_index("user_id")
    db.items.create_index("owner_id")
    db.items.create_index([("is_available", ASCENDING), ("category", ASCENDING)])
    db.borrow_requests.create_index(
        [
            ("item_id", ASCENDING),
            ("status", ASCENDING),
            ("start_date", ASCENDING),
            ("end_date", ASCENDING),
        ]
    )
    db.borrow_requests.create_index("owner_id")
    db.borrow_requests.create_index("borrower_id")
    db.reviews.create_index(
        [("request_id", ASCENDING), ("reviewer_id", ASCENDING)],
        unique=True,
    )
    db.reviews.create_index("reviewee_id")


def connect_to_mongo() -> Database:
    """Initialize MongoDB Atlas client (or in-memory mongomock if MONGO_URI is unset) and ensure indexes."""
    global _client, _db, _using_mock
    settings = get_settings()
    if not settings.MONGO_URI or "<username>" in settings.MONGO_URI:
        _client = mongomock.MongoClient()
        _db = _client[settings.MONGO_DB_NAME]
        _using_mock = True
        ensure_indexes(_db)
        return _db

    _using_mock = False
    client_kwargs: dict = {"serverSelectionTimeoutMS": 10000}
    if settings.MONGO_URI.startswith("mongodb+srv://") or "tls=true" in settings.MONGO_URI.lower():
        client_kwargs["tlsCAFile"] = certifi.where()

    _client = MongoClient(settings.MONGO_URI, **client_kwargs)
    _db = _client[settings.MONGO_DB_NAME]
    _client.admin.command("ping")
    ensure_indexes(_db)
    return _db


def is_using_mock_db() -> bool:
    """Return True when running on the in-memory mongomock fallback."""
    return _using_mock


def close_mongo_connection() -> None:
    """Close MongoDB client cleanly on shutdown."""
    global _client, _db
    if _client is not None:
        _client.close()
    _client = None
    _db = None


def set_database(db: Database | None) -> None:
    """Override the active database instance (useful for testing)."""
    global _db
    _db = db


def get_db() -> Database:
    """Return the active PyMongo Database instance."""
    if _db is None:
        return connect_to_mongo()
    return _db
