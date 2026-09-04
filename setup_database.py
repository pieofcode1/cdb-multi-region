"""
Setup script – creates the Cosmos DB database and container.
Run this once before executing any demos.
"""

from demos.cosmosdb import config
from demos.cosmosdb.client_factory import ensure_database_and_container
from helpers import banner, success, info


def main():
    banner("Azure Cosmos DB Multi-Region Demo – Setup")

    info(f"Endpoint  : {config.COSMOS_ENDPOINT}")
    info(f"Database  : {config.DATABASE_NAME}")
    info(f"Container : {config.CONTAINER_NAME}")
    info(f"Partition : {config.PARTITION_KEY_PATH}")
    info(f"Regions   : {', '.join(config.REGIONS)}")
    print()

    info("Creating database and container (idempotent)…")
    db, container = ensure_database_and_container(throughput=1000)

    success(f"Database  '{config.DATABASE_NAME}' ready.")
    success(f"Container '{config.CONTAINER_NAME}' ready.")
    print()
    info("You can now run individual demos or use run_all_demos.py")
    print()


if __name__ == "__main__":
    main()
