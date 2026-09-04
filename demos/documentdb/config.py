"""Environment configuration for Azure DocumentDB demos."""

from __future__ import annotations

import os
from dataclasses import dataclass
from urllib.parse import quote_plus

from dotenv import load_dotenv

__all__ = ["DocumentDbConfig", "load_documentdb_config"]

load_dotenv()


@dataclass(frozen=True)
class DocumentDbConfig:
    """Connection and resource settings for an active-passive cluster pair."""

    primary_cluster: str
    replica_cluster: str
    username: str
    password: str
    database: str = "MultiRegionDemo"
    collection: str = "Orders"

    @property
    def primary_uri(self) -> str:
        return self._uri(self.primary_cluster)

    @property
    def replica_uri(self) -> str:
        return self._uri(self.replica_cluster)

    @property
    def global_uri(self) -> str:
        return self._uri(f"{self.primary_cluster}.global")

    def _uri(self, host: str) -> str:
        username = quote_plus(self.username)
        password = quote_plus(self.password)
        return (
            f"mongodb+srv://{username}:{password}@{host}.mongocluster.cosmos.azure.com/"
            "?tls=true&authMechanism=SCRAM-SHA-256&retryWrites=false&maxIdleTimeMS=120000"
        )


def load_documentdb_config() -> DocumentDbConfig:
    """Load DocumentDB settings, failing only when this backend is selected."""
    required_names = (
        "DOCUMENTDB_PRIMARY_CLUSTER",
        "DOCUMENTDB_REPLICA_CLUSTER",
        "DOCUMENTDB_ADMIN_USER",
        "DOCUMENTDB_ADMIN_PASSWORD",
    )
    values = {name: os.getenv(name) for name in required_names}
    missing = [name for name, value in values.items() if not value]
    if missing:
        names = ", ".join(missing)
        raise ValueError(f"Missing required Azure DocumentDB settings: {names}")

    return DocumentDbConfig(
        primary_cluster=values["DOCUMENTDB_PRIMARY_CLUSTER"] or "",
        replica_cluster=values["DOCUMENTDB_REPLICA_CLUSTER"] or "",
        username=values["DOCUMENTDB_ADMIN_USER"] or "",
        password=values["DOCUMENTDB_ADMIN_PASSWORD"] or "",
        database=os.getenv("DOCUMENTDB_DATABASE", "MultiRegionDemo"),
        collection=os.getenv("DOCUMENTDB_COLLECTION", "Orders"),
    )