"""PyMongo clients for Azure DocumentDB primary, replica, and global endpoints."""

from __future__ import annotations

from functools import lru_cache

from pymongo import MongoClient
from pymongo.collection import Collection

from demos.documentdb.config import DocumentDbConfig, load_documentdb_config

__all__ = ["get_collection", "get_documentdb_client"]


@lru_cache(maxsize=3)
def get_documentdb_client(endpoint: str = "global") -> MongoClient:
    """Return a cached client for the requested DocumentDB endpoint."""
    config = load_documentdb_config()
    uris = {
        "primary": config.primary_uri,
        "replica": config.replica_uri,
        "global": config.global_uri,
    }
    try:
        uri = uris[endpoint]
    except KeyError as exc:
        raise ValueError(f"Unknown DocumentDB endpoint: {endpoint}") from exc
    return MongoClient(uri, appname="cdb-multi-region-demo")


def get_collection(
    endpoint: str = "global",
    config: DocumentDbConfig | None = None,
) -> Collection:
    """Return the configured demo collection for an endpoint."""
    settings = config or load_documentdb_config()
    return get_documentdb_client(endpoint)[settings.database][settings.collection]