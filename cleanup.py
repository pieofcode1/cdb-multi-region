"""
Cleanup – deletes the demo database and all its data.
Run this after the demo to avoid ongoing charges.
"""

from demos.cosmosdb import config
from demos.cosmosdb.client_factory import get_client
from helpers import banner, success, info, warn


def main():
    banner("Cleanup – Deleting Demo Database")

    info(f"Database to delete: {config.DATABASE_NAME}")
    print()

    response = input(f"  Are you sure you want to delete '{config.DATABASE_NAME}'? [y/N] ")
    if response.strip().lower() != "y":
        warn("Cancelled. No data was deleted.")
        return

    client = get_client()
    try:
        client.delete_database(config.DATABASE_NAME)
        success(f"Database '{config.DATABASE_NAME}' deleted successfully.")
    except Exception as exc:
        warn(f"Could not delete database: {exc}")

    print()


if __name__ == "__main__":
    main()
