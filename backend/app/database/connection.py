import logging

import certifi
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app.config import settings


logger = logging.getLogger(__name__)

client = None
database = None


def _build_client_kwargs(uri: str) -> dict:
    kwargs: dict = {"serverSelectionTimeoutMS": 5000}
    lowered = uri.lower()
    if lowered.startswith("mongodb+srv://") or "tls=true" in lowered or "ssl=true" in lowered:
        kwargs["tlsCAFile"] = certifi.where()
    return kwargs


def connect_database() -> bool:
    global client, database

    if client is not None and database is not None:
        return True

    if not settings.MONGODB_URI:
        logger.warning(
            "MongoDB URI is not configured; database-dependent routes are unavailable."
        )
        return False

    candidate_client = None
    try:
        candidate_client = MongoClient(
            settings.MONGODB_URI,
            **_build_client_kwargs(settings.MONGODB_URI),
        )

        candidate_client.admin.command("ping")
        candidate_database = candidate_client[settings.MONGODB_DATABASE]
    except PyMongoError:
        if candidate_client is not None:
            candidate_client.close()
        client = None
        database = None
        logger.error(
            "MongoDB connection failed; check MONGODB_URI and database network access."
        )
        return False

    client = candidate_client
    database = candidate_database
    logger.info("MongoDB connection established.")
    return True


def get_database():
    return database


def get_users_collection():
    if database is None:
        return None

    return database["users"]


def is_database_ready() -> bool:
    if client is None or database is None:
        return False

    try:
        client.admin.command("ping")
    except PyMongoError:
        logger.warning("MongoDB readiness check failed.")
        return False

    return True


def close_database():
    global client, database

    try:
        if client is not None:
            client.close()
    finally:
        client = None
        database = None