from pymongo import MongoClient
from app.config import settings

client = None
database = None


def connect_database():
    global client, database

    if not settings.MONGODB_URI:
        print("MongoDB URI not configured. Running without database.")
        return

    try:
        client = MongoClient(
            settings.MONGODB_URI,
            serverSelectionTimeoutMS=5000
        )

        client.admin.command("ping")

        database = client[settings.MONGODB_DATABASE]

        print("MongoDB connected successfully!")

    except Exception as error:
        print(f"MongoDB connection failed: {error}")
        client = None
        database = None


def get_database():
    return database


def get_users_collection():
    if database is None:
        return None

    return database["users"]


def close_database():
    global client, database

    if client:
        client.close()

    client = None
    database = None