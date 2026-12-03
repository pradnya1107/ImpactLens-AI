from datetime import datetime, timezone
import re
from typing import Any

from pymongo import ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.database.connection import get_database


COLLECTION_NAME = "research_runs"
_RESEARCH_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,128}$")
_indexed_collections: set[int] = set()


def validate_research_id(research_id: str) -> str:
    if not isinstance(research_id, str):
        raise ValueError("Research ID must be a string.")

    cleaned = research_id.strip()
    if not cleaned or not _RESEARCH_ID_PATTERN.match(cleaned):
        raise ValueError("Invalid research ID.")

    return cleaned


def ensure_research_indexes(collection: Any) -> None:
    if not hasattr(collection, "create_index"):
        return

    collection_identity = id(collection)
    if collection_identity in _indexed_collections:
        return

    try:
        collection.create_index([("research_id", ASCENDING)], unique=True)
        collection.create_index([("user_email", ASCENDING), ("created_at", DESCENDING)])
        _indexed_collections.add(collection_identity)
    except PyMongoError as error:
        raise RuntimeError("Unable to initialize research indexes in MongoDB.") from error


def get_research_collection():
    database = get_database()

    if database is None:
        raise RuntimeError("MongoDB is not connected.")

    collection = database[COLLECTION_NAME]
    ensure_research_indexes(collection)
    return collection


def save_research_run(
    research_result: dict,
    user_email: str,
    user_role: str,
) -> dict:
    collection = get_research_collection()

    raw_research_id = research_result.get("research_id")
    if not raw_research_id:
        raise ValueError("Research ID is missing.")

    research_id = validate_research_id(raw_research_id)
    normalized_email = user_email.strip().lower()
    if not normalized_email:
        raise ValueError("User email is required.")

    document = {
        "research_id": research_id,
        "user_email": normalized_email,
        "user_role": user_role.strip().lower(),
        "question": research_result.get("question", ""),
        "status": research_result.get("status", "completed"),
        "research_plan": research_result.get("research_plan", {}),
        "sources": research_result.get("sources", []),
        "verified_sources": research_result.get("verified_sources", []),
        "verification_notes": research_result.get("verification_notes", []),
        "analysis": research_result.get("analysis", {}),
        "final_report": research_result.get("final_report", ""),
        "errors": research_result.get("errors", []),
        "visibility": research_result.get("visibility", "private"),
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = collection.insert_one(document)
        if hasattr(result, "inserted_id") and result.inserted_id is not None:
            document["_id"] = str(result.inserted_id)
    except DuplicateKeyError as error:
        raise ValueError("Research ID already exists.") from error
    except PyMongoError as error:
        raise RuntimeError("Unable to save research in MongoDB.") from error

    return document


def get_user_research(
    user_email: str,
    limit: int = 20,
) -> list[dict]:
    if limit <= 0:
        raise ValueError("Limit must be a positive integer.")

    collection = get_research_collection()
    normalized_email = user_email.strip().lower()

    try:
        records = (
            collection.find({"user_email": normalized_email})
            .sort("created_at", -1)
            .limit(limit)
        )

        results = []
        for record in records:
            if "_id" in record:
                record["_id"] = str(record["_id"])
            results.append(record)

        return results
    except PyMongoError as error:
        raise RuntimeError("Unable to retrieve research history.") from error


def get_research_run_by_id(
    research_id: str,
    user_email: str,
    allow_all: bool = False,
) -> dict | None:
    cleaned_id = validate_research_id(research_id)
    collection = get_research_collection()

    query: dict[str, Any] = {"research_id": cleaned_id}
    if not allow_all:
        query["user_email"] = user_email.strip().lower()

    try:
        record = collection.find_one(query)
        if record is None:
            return None
        if "_id" in record:
            record["_id"] = str(record["_id"])
        return record
    except PyMongoError as error:
        raise RuntimeError("Unable to retrieve research run.") from error


def list_all_research(limit: int = 50) -> list[dict]:
    if limit <= 0:
        raise ValueError("Limit must be a positive integer.")

    collection = get_research_collection()
    try:
        records = collection.find({}).sort("created_at", -1).limit(limit)
        results = []
        for record in records:
            if "_id" in record:
                record["_id"] = str(record["_id"])
            results.append(record)
        return results
    except PyMongoError as error:
        raise RuntimeError("Unable to retrieve research records.") from error


def list_shared_reports(limit: int = 20) -> list[dict]:
    if limit <= 0:
        raise ValueError("Limit must be a positive integer.")

    collection = get_research_collection()
    try:
        records = (
            collection.find({"visibility": "shared"})
            .sort("created_at", -1)
            .limit(limit)
        )
        results = []
        for record in records:
            if "_id" in record:
                record["_id"] = str(record["_id"])
            results.append(record)
        return results
    except PyMongoError as error:
        raise RuntimeError("Unable to retrieve shared reports.") from error


def get_shared_report_by_id(research_id: str) -> dict | None:
    cleaned_id = validate_research_id(research_id)
    collection = get_research_collection()
    try:
        record = collection.find_one({"research_id": cleaned_id, "visibility": "shared"})
        if record is None:
            return None
        if "_id" in record:
            record["_id"] = str(record["_id"])
        return record
    except PyMongoError as error:
        raise RuntimeError("Unable to retrieve shared report.") from error


def update_research_visibility(
    research_id: str,
    visibility: str,
    user_email: str,
    allow_all: bool = False,
) -> dict | None:
    cleaned_id = validate_research_id(research_id)
    normalized_visibility = visibility.strip().lower()
    if normalized_visibility not in {"private", "shared"}:
        raise ValueError("Visibility must be 'private' or 'shared'.")

    collection = get_research_collection()
    query: dict[str, Any] = {"research_id": cleaned_id}
    if not allow_all:
        query["user_email"] = user_email.strip().lower()

    try:
        existing = collection.find_one(query)
        if existing is None:
            return None
        collection.update_one(query, {"$set": {"visibility": normalized_visibility}})
        updated = collection.find_one(query)
        if updated and "_id" in updated:
            updated["_id"] = str(updated["_id"])
        return updated
    except PyMongoError as error:
        raise RuntimeError("Unable to update research visibility.") from error
