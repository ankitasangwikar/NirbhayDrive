import logging

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

from app.config import settings
from app.errors import ServiceUnavailableError

logger = logging.getLogger("nirbhay.database")

DETECTIONS = "detections"
INCIDENTS = "incidents"
RISK_ASSESSMENTS = "risk_assessments"
ALERTS = "alerts"

_client: AsyncIOMotorClient | None = None


async def connect_to_mongo() -> bool:
    """Create the client, verify connectivity and create indexes. Returns True if MongoDB is reachable."""
    global _client
    _client = AsyncIOMotorClient(settings.MONGO_URL, serverSelectionTimeoutMS=3000, tz_aware=True)
    db = _client[settings.DB_NAME]
    try:
        await db.command("ping")
        await ensure_indexes(db)
        logger.info("Connected to MongoDB database '%s'", settings.DB_NAME)
        return True
    except PyMongoError as exc:
        # App still starts; /api/health reports "disconnected" and DB routes return 503.
        logger.error("MongoDB is unavailable at startup (%s)", type(exc).__name__)
        return False


def close_mongo_connection() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None


def get_database() -> AsyncIOMotorDatabase:
    if _client is None:
        raise ServiceUnavailableError("Database client is not initialised")
    return _client[settings.DB_NAME]


async def get_db() -> AsyncIOMotorDatabase:
    """FastAPI dependency for routes that need the database."""
    return get_database()


async def get_db_optional() -> AsyncIOMotorDatabase | None:
    """FastAPI dependency for the health check (must work even without a DB)."""
    return _client[settings.DB_NAME] if _client is not None else None


async def ping_database(db) -> bool:
    try:
        await db.command("ping")
        return True
    except Exception:
        return False


async def ensure_indexes(db) -> None:
    await db[DETECTIONS].create_index("detection_id", unique=True)
    await db[DETECTIONS].create_index([("vehicle_id", ASCENDING), ("timestamp", DESCENDING)])
    await db[DETECTIONS].create_index([("timestamp", DESCENDING)])
    await db[DETECTIONS].create_index([("received_at", DESCENDING)])

    await db[INCIDENTS].create_index("incident_id", unique=True)
    await db[INCIDENTS].create_index([("timestamp", DESCENDING)])
    await db[INCIDENTS].create_index([("severity", ASCENDING), ("status", ASCENDING)])
    await db[INCIDENTS].create_index([("updated_at", DESCENDING)])

    await db[RISK_ASSESSMENTS].create_index("assessment_id", unique=True)
    await db[RISK_ASSESSMENTS].create_index([("incident_id", ASCENDING), ("created_at", DESCENDING)])

    await db[ALERTS].create_index("alert_id", unique=True)
    await db[ALERTS].create_index("open_key", unique=True, sparse=True)
    await db[ALERTS].create_index([("incident_id", ASCENDING), ("status", ASCENDING)])
    await db[ALERTS].create_index([("timestamp", DESCENDING)])
    await db[ALERTS].create_index([("updated_at", DESCENDING)])
