"""
Cosmos DB client factory.
Creates CosmosClient instances configured for specific preferred regions.
Follows best practice: singleton-per-region pattern with Direct mode.

Auth strategy:
  - If COSMOS_KEY is set, key-based auth is used.
  - Otherwise, Azure AD (Entra ID) auth via DefaultAzureCredential is used.
"""

from azure.cosmos import CosmosClient, PartitionKey
from azure.cosmos.exceptions import CosmosResourceExistsError
from azure.identity import DefaultAzureCredential

import config

# ── Credential ───────────────────────────────────────────────────────────
def _build_credential():
    """Pick credential based on COSMOS_AUTH_MODE config."""
    mode = config.COSMOS_AUTH_MODE
    if mode == "key" and config.COSMOS_KEY:
        return config.COSMOS_KEY
    if mode == "aad" or not config.COSMOS_KEY:
        return DefaultAzureCredential()
    # "auto" – prefer key when available
    return config.COSMOS_KEY


_credential = _build_credential()

# ── Client cache (singleton per preferred-region list) ───────────────────
_client_cache: dict[str, CosmosClient] = {}


def get_client(preferred_regions: list[str] | None = None) -> CosmosClient:
    """
    Return a cached CosmosClient with the given preferred region list.
    If no regions are specified, all configured regions are used (primary first).
    """
    regions = preferred_regions or config.REGIONS
    cache_key = ",".join(regions)

    if cache_key not in _client_cache:
        _client_cache[cache_key] = CosmosClient(
            url=config.COSMOS_ENDPOINT,
            credential=_credential,
            preferred_locations=regions,
            enable_diagnostics_logging=True,
        )
    return _client_cache[cache_key]


def get_database(client: CosmosClient | None = None):
    """Return the demo database proxy."""
    c = client or get_client()
    return c.get_database_client(config.DATABASE_NAME)


def get_container(client: CosmosClient | None = None):
    """Return the demo container proxy."""
    db = get_database(client)
    return db.get_container_client(config.CONTAINER_NAME)


def ensure_database_and_container(throughput: int = 1000):
    """
    Idempotently create the database (autoscale) and container.
    Returns (database_proxy, container_proxy).
    """
    client = get_client()

    # Database
    try:
        db = client.create_database_if_not_exists(
            id=config.DATABASE_NAME,
            offer_throughput=throughput,
        )
    except CosmosResourceExistsError:
        db = client.get_database_client(config.DATABASE_NAME)

    # Container with hierarchical/composite partition key
    try:
        container = db.create_container_if_not_exists(
            id=config.CONTAINER_NAME,
            partition_key=PartitionKey(path=config.PARTITION_KEY_PATH),
            default_ttl=-1,  # no auto-expiry, but TTL enabled
        )
    except CosmosResourceExistsError:
        container = db.get_container_client(config.CONTAINER_NAME)

    return db, container
