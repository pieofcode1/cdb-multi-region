"""Environment configuration for Azure Cosmos DB demos."""

import os
import sys
from dotenv import load_dotenv

load_dotenv()


def _require(var_name: str) -> str:
    """Return the value of an env var or exit with a clear message."""
    value = os.getenv(var_name)
    if not value:
        print(f"\n[ERROR] Required environment variable '{var_name}' is not set.")
        print("        Copy .env.example to .env and fill in your values.\n")
        sys.exit(1)
    return value


COSMOS_ENDPOINT: str = _require("COSMOS_ENDPOINT")
COSMOS_KEY: str | None = os.getenv("COSMOS_KEY")
COSMOS_AUTH_MODE: str = os.getenv("COSMOS_AUTH_MODE", "auto").lower()
DATABASE_NAME: str = os.getenv("COSMOS_DATABASE", "MultiRegionDemo")
CONTAINER_NAME: str = os.getenv("COSMOS_CONTAINER", "Orders")
PARTITION_KEY_PATH: str = os.getenv("COSMOS_PARTITION_KEY", "/regionId")
_raw_regions: str = os.getenv("COSMOS_REGIONS", "East US,West US,West Europe")
REGIONS: list[str] = [r.strip() for r in _raw_regions.split(",") if r.strip()]
PRIMARY_REGION: str = REGIONS[0] if REGIONS else "East US"
