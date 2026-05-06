from urllib.parse import urlsplit, urlunsplit

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import PyMongoError

from app.core.config import settings


class MongoDB:
    client: AsyncIOMotorClient = None
    db = None
    available: bool = False


db_client = MongoDB()


async def connect_to_mongo():
    print("Connecting to MongoDB...")
    mongo_url = settings.MONGO_URL
    db_client.client = AsyncIOMotorClient(
        mongo_url,
        serverSelectionTimeoutMS=settings.MONGO_SERVER_SELECTION_TIMEOUT_MS,
    )
    try:
        await db_client.client.admin.command("ping")
        db_client.db = db_client.client[settings.mongo_db_name]
        db_client.available = True
        print(f"Connected to MongoDB: {_mask_mongo_url(mongo_url)}")
    except (PyMongoError, OSError) as e:
        db_client.client.close()
        db_client.client = None
        db_client.db = None
        db_client.available = False
        print(f"MongoDB connection failed: {_mask_mongo_url(mongo_url)} - {e}")
        raise


async def close_mongo_connection():
    if db_client.client:
        print("Closing MongoDB connection...")
        db_client.client.close()
        db_client.client = None
        db_client.db = None
        db_client.available = False
        print("MongoDB connection closed.")


def _mask_mongo_url(mongo_url: str) -> str:
    """Mask MongoDB password in logs."""
    parsed = urlsplit(mongo_url)
    if not parsed.username:
        return mongo_url

    auth = f"{parsed.username}:***@"
    host = parsed.hostname or ""
    port = f":{parsed.port}" if parsed.port else ""
    netloc = f"{auth}{host}{port}"
    return urlunsplit((parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment))
