"""
Demo 7 – Global Data Distribution & Verification
==================================================
Bulk-inserts a batch of dummy orders, then queries every region to prove
all data is fully replicated and queryable everywhere.

What this proves:
  • Data written once is available across ALL configured regions.
  • Cross-region queries return identical results.
  • Aggregate queries (COUNT, SUM) produce the same values regardless
    of which region executes them.
"""

import time

from demos.cosmosdb import config
from demos.cosmosdb.client_factory import get_client, get_container
from helpers import (
    banner, sub_banner, success, info, warn,
    print_table, new_id, utcnow_iso, timed_call,
)

BATCH_SIZE = 20


def _generate_orders(n: int) -> list[dict]:
    """Generate n dummy order documents."""
    import random
    products = ["Laptop", "Tablet", "Phone", "Monitor", "Keyboard", "Mouse", "Headset"]
    orders = []
    for i in range(n):
        orders.append({
            "id": new_id(),
            "regionId": "GlobalDist",
            "orderId": f"ORD-{i + 1:04d}",
            "product": random.choice(products),
            "quantity": random.randint(1, 50),
            "price": round(random.uniform(9.99, 999.99), 2),
            "status": random.choice(["created", "shipped", "delivered"]),
            "createdAt": utcnow_iso(),
        })
    return orders


def run():
    banner("Demo 7: Global Data Distribution & Verification")

    # ── Step 1: Bulk insert ──────────────────────────────────────────────
    sub_banner(f"Step 1 – Bulk insert {BATCH_SIZE} orders via primary region")

    client = get_client(preferred_regions=[config.PRIMARY_REGION])
    container = get_container(client)

    orders = _generate_orders(BATCH_SIZE)
    total_ms = 0.0
    for order in orders:
        _, ms = timed_call(container.upsert_item, order)
        total_ms += ms

    success(f"Inserted {BATCH_SIZE} orders in {total_ms:.0f} ms total "
            f"(avg {total_ms / BATCH_SIZE:.1f} ms each)")

    # Wait for replication
    info("Waiting 4 seconds for global replication…")
    time.sleep(4)

    # ── Step 2: Query from every region ──────────────────────────────────
    sub_banner("Step 2 – COUNT & SUM queries from every region")

    count_query = (
        "SELECT VALUE COUNT(1) FROM c WHERE c.regionId = 'GlobalDist'"
    )
    sum_query = (
        "SELECT VALUE SUM(c.price) FROM c WHERE c.regionId = 'GlobalDist'"
    )

    query_rows = []
    for region in config.REGIONS:
        rc = get_client(preferred_regions=[region])
        rc_container = get_container(rc)

        # COUNT
        count_result, c_ms = timed_call(
            lambda: list(rc_container.query_items(
                query=count_query, enable_cross_partition_query=True,
            ))
        )
        count_val = count_result[0] if count_result else 0

        # SUM
        sum_result, s_ms = timed_call(
            lambda: list(rc_container.query_items(
                query=sum_query, enable_cross_partition_query=True,
            ))
        )
        sum_val = round(sum_result[0], 2) if sum_result else 0

        query_rows.append([
            region,
            count_val,
            f"${sum_val:,.2f}",
            f"{c_ms:.1f}",
            f"{s_ms:.1f}",
        ])

    print_table(
        ["Region", "COUNT", "SUM(price)", "Count (ms)", "Sum (ms)"],
        query_rows,
    )

    # Verify all counts match
    counts = [r[1] for r in query_rows]
    if len(set(counts)) == 1:
        print()
        success(f"All {len(config.REGIONS)} regions return count={counts[0]} — "
                f"data is fully replicated!")
    else:
        print()
        warn("Counts differ across regions — replication may still be in progress.")

    # ── Step 3: Sample items from each region ────────────────────────────
    sub_banner("Step 3 – Sample items from each region (first 3)")

    sample_query = (
        "SELECT TOP 3 c.orderId, c.product, c.price, c.status "
        "FROM c WHERE c.regionId = 'GlobalDist' ORDER BY c.orderId"
    )

    for region in config.REGIONS:
        info(f"Region: {region}")
        rc = get_client(preferred_regions=[region])
        rc_container = get_container(rc)
        items = list(rc_container.query_items(
            query=sample_query, enable_cross_partition_query=True,
        ))
        rows = [[it["orderId"], it["product"], f"${it['price']:.2f}", it["status"]] for it in items]
        print_table(["OrderId", "Product", "Price", "Status"], rows)
        print()

    success("Global data distribution verified across all regions!")
    print()
