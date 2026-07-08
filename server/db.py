from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from pymongo import ASCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError


MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "markpresent")

_client: MongoClient | None = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=2000)
    return _client


def get_database() -> Database:
    return get_client()[MONGODB_DATABASE]


def compilations_collection() -> Collection:
    return get_database()["compilations"]


def ping_database() -> dict[str, Any]:
    try:
        get_client().admin.command("ping")
    except ServerSelectionTimeoutError as exc:
        return {
            "connected": False,
            "uri": MONGODB_URI,
            "database": MONGODB_DATABASE,
            "error": str(exc),
        }

    return {
        "connected": True,
        "uri": MONGODB_URI,
        "database": MONGODB_DATABASE,
    }


def ensure_indexes() -> None:
    compilations_collection().create_index([("created_at", ASCENDING)])
    compilations_collection().create_index([("status", ASCENDING)])


def save_compilation(document: dict[str, Any]) -> str | None:
    record = {
        **document,
        "created_at": datetime.now(timezone.utc),
    }
    try:
        result = compilations_collection().insert_one(record)
    except PyMongoError:
        return None
    return str(result.inserted_id)
