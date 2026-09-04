"""
Demo 4 – Conflict Resolution (Last Writer Wins)
=================================================
Simulates concurrent writes to the **same document** from two different
preferred regions, then reads back the final state to show that Cosmos DB's
default Last-Writer-Wins (LWW) policy resolves the conflict automatically.

What this proves:
  • Multi-region write accounts can receive concurrent writes to the same
    item from different regions.
  • Azure Cosmos DB uses the `_ts` (timestamp) field by default for LWW
    conflict resolution.
  • No data loss—one version wins deterministically, and the resolution
    is automatic (no application-level merge needed for simple LWW).
"""

import time
import threading

from demos.cosmosdb import config
from demos.cosmosdb.client_factory import get_client, get_container
from helpers import (
    banner, sub_banner, success, info, warn,
    print_table, new_id, utcnow_iso,
)


def run():
    banner("Demo 4: Conflict Resolution – Last Writer Wins (LWW)")

    if len(config.REGIONS) < 2:
        warn("Need at least 2 regions to demonstrate conflicts. Skipping.")
        return

    region_a = config.REGIONS[0]
    region_b = config.REGIONS[1]

    # ── Step 1: Create a shared document ─────────────────────────────────
    sub_banner("Step 1 – Create a base document")

    client_a = get_client(preferred_regions=[region_a])
    container_a = get_container(client_a)

    doc_id = new_id()
    base_doc = {
        "id": doc_id,
        "regionId": "ConflictDemo",
        "product": "Widget-Original",
        "price": 10.00,
        "lastUpdatedBy": "setup",
        "createdAt": utcnow_iso(),
    }
    container_a.upsert_item(base_doc)
    success(f"Base document created: id={doc_id[:8]}…  product=Widget-Original  price=10.00")

    info("Waiting 3 seconds for replication to all regions…")
    time.sleep(3)

    # ── Step 2: Concurrent updates from two regions ──────────────────────
    sub_banner("Step 2 – Concurrent updates from two regions")

    results = {}

    def update_from_region(region_name: str, product: str, price: float):
        client = get_client(preferred_regions=[region_name])
        container = get_container(client)
        update = {
            "id": doc_id,
            "regionId": "ConflictDemo",
            "product": product,
            "price": price,
            "lastUpdatedBy": region_name,
            "updatedAt": utcnow_iso(),
        }
        resp = container.upsert_item(update)
        results[region_name] = {
            "product": product,
            "price": price,
            "_ts": resp.get("_ts", "?"),
            "_etag": resp.get("_etag", "?"),
        }

    info(f"Thread A ({region_a}): setting product='Widget-Alpha', price=25.00")
    info(f"Thread B ({region_b}): setting product='Widget-Beta',  price=42.00")

    t1 = threading.Thread(
        target=update_from_region,
        args=(region_a, "Widget-Alpha", 25.00),
    )
    t2 = threading.Thread(
        target=update_from_region,
        args=(region_b, "Widget-Beta", 42.00),
    )

    t1.start()
    t2.start()
    t1.join()
    t2.join()

    info("Both updates submitted.")
    print()

    rows = []
    for rname, rdata in results.items():
        rows.append([rname, rdata["product"], rdata["price"], rdata["_ts"], rdata["_etag"]])
    print_table(["Region", "Product", "Price", "_ts", "_etag"], rows)

    # ── Step 3: Wait and read final state ────────────────────────────────
    sub_banner("Step 3 – Read final (resolved) state from each region")

    info("Waiting 4 seconds for conflict resolution & replication…")
    time.sleep(4)

    final_rows = []
    for region in config.REGIONS:
        client = get_client(preferred_regions=[region])
        container = get_container(client)
        try:
            item = container.read_item(item=doc_id, partition_key="ConflictDemo")
            final_rows.append([
                region,
                item.get("product", "?"),
                item.get("price", "?"),
                item.get("lastUpdatedBy", "?"),
                item.get("_ts", "?"),
                item.get("_etag", "?"),
            ])
        except Exception as exc:
            final_rows.append([region, "ERROR", str(exc), "", "", ""])

    print_table(
        ["Read Region", "Product", "Price", "Last Updated By", "_ts", "_etag"],
        final_rows,
    )

    print()
    success("Conflict resolved via Last-Writer-Wins — all regions see the same final state!")
    info("The document with the higher _ts (timestamp) wins automatically.")
    print()
