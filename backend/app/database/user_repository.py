from datetime import datetime, timezone
from typing import Any

from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.auth.security import ALLOWED_ROLES, hash_password
from app.database.connection import get_users_collection


_indexed_user_collections: set[int] = set()


def _ensure_user_indexes(collection: Any) -> None:
    if not hasattr(collection, "create_index"):
        return

    collection_id = id(collection)
    if collection_id in _indexed_user_collections:
        return

    try:
        collection.create_index([("email", ASCENDING)], unique=True)
        _indexed_user_collections.add(collection_id)
    except PyMongoError as error:
        raise RuntimeError("Unable to initialize user indexes in MongoDB.") from error


def _require_users_collection():
    users = get_users_collection()
    if users is None:
        raise RuntimeError("Database is not configured")
    _ensure_user_indexes(users)
    return users


def serialize_user(user_doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": user_doc.get("name", ""),
        "email": user_doc["email"],
        "role": str(user_doc.get("role", "viewer")).strip().lower(),
        "is_active": bool(user_doc.get("is_active", True)),
    }


def get_user_by_email(email: str) -> dict[str, Any] | None:
    users = _require_users_collection()
    normalized = email.strip().lower()
    try:
        return users.find_one({"email": normalized})
    except PyMongoError as error:
        raise RuntimeError("Unable to query user account.") from error


def list_users() -> list[dict[str, Any]]:
    users = _require_users_collection()
    try:
        records = users.find({})
        return [serialize_user(record) for record in records]
    except PyMongoError as error:
        raise RuntimeError("Unable to list users.") from error


def create_user(
    name: str,
    email: str,
    password: str,
    role: str = "viewer",
) -> dict[str, Any]:
    users = _require_users_collection()
    normalized_email = email.strip().lower()
    normalized_role = role.strip().lower()

    if normalized_role not in ALLOWED_ROLES:
        raise ValueError("Invalid role specified.")

    existing = users.find_one({"email": normalized_email})
    if existing is not None:
        raise ValueError("An account with this email already exists.")

    now = datetime.now(timezone.utc)
    document = {
        "name": name.strip(),
        "email": normalized_email,
        "password": hash_password(password),
        "role": normalized_role,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }

    try:
        users.insert_one(document)
    except DuplicateKeyError as error:
        raise ValueError("An account with this email already exists.") from error
    except PyMongoError as error:
        raise RuntimeError("Unable to create user account.") from error

    return serialize_user(document)


def update_user_role_or_status(
    email: str,
    role: str | None = None,
    is_active: bool | None = None,
) -> dict[str, Any] | None:
    users = _require_users_collection()
    normalized_email = email.strip().lower()

    updates: dict[str, Any] = {}
    if role is not None:
        normalized_role = role.strip().lower()
        if normalized_role not in ALLOWED_ROLES:
            raise ValueError("Invalid role specified.")
        updates["role"] = normalized_role

    if is_active is not None:
        updates["is_active"] = bool(is_active)

    if not updates:
        raise ValueError("No valid fields provided for update.")

    updates["updated_at"] = datetime.now(timezone.utc)

    try:
        existing = users.find_one({"email": normalized_email})
        if existing is None:
            return None
        users.update_one({"email": normalized_email}, {"$set": updates})
        updated = users.find_one({"email": normalized_email})
        return serialize_user(updated) if updated else None
    except PyMongoError as error:
        raise RuntimeError("Unable to update user account.") from error
