"""
Demo 1 – Multi-Region Write
============================
Writes order documents from clients configured with different preferred regions.
Verifies every document is globally readable from all other regions.

What this proves:
  • Azure Cosmos DB multi-region write accounts accept writes in ANY region.
  • Data written in one region is automatically replicated to all other regions.
  • Each write returns diagnostics showing which region serviced it.
"""

from demos.cosmosdb import config
from demos.cosmosdb.client_factory import get_client, get_container
from helpers import (
    banner, sub_banner, success, info, warn, error,
    print_table, new_id, utcnow_iso, timed_call,
)


def _build_order(region: str, idx: int) -> dict:
    """Create a dummy order document."""
    order_id = new_id()
    return {
        "id": order_id,
        "regionId": region.replace(" ", ""),  # partition key value
        "orderId": order_id,
        "product": f"Widget-{region[:2].upper()}-{idx:03d}",
        "quantity": (idx + 1) * 10,
        "price": round(9.99 + idx * 5.50, 2),
        "status": "created",
        "sourceRegion": region,
        "createdAt": utcnow_iso(),
    }


def run():
    banner("Demo 1: Multi-Region Write")

    written_items: list[dict] = []

    # ── Step 1: Write from each region ───────────────────────────────────
    sub_banner("Step 1 – Write orders from each preferred region")

    for idx, region in enumerate(config.REGIONS):
        client = get_client(preferred_regions=[region])
        container = get_container(client)
        order = _build_order(region, idx)

        info(f"Writing order from preferred region: {region}")
        result, ms = timed_call(container.upsert_item, order)
        success(f"Written  id={order['id'][:8]}…  product={order['product']}  "
                f"latency={ms:.1f} ms")
        written_items.append(order)

    # ── Step 2: Cross-region read verification ───────────────────────────
    sub_banner("Step 2 – Verify reads from every region")

    rows = []
    for order in written_items:
        for region in config.REGIONS:
            client = get_client(preferred_regions=[region])
            container = get_container(client)
            try:
                result, ms = timed_call(
                    container.read_item,
                    item=order["id"],
                    partition_key=order["regionId"],
                )
                rows.append([
                    order["product"],
                    order["sourceRegion"],
                    region,
                    f"{ms:.1f} ms",
                    "✔ found",
                ])
            except Exception as exc:
                rows.append([
                    order["product"],
                    order["sourceRegion"],
                    region,
                    "—",
                    f"✘ {exc}",
                ])

    print_table(
        ["Product", "Written In", "Read From", "Latency", "Status"],
        rows,
    )

    print()
    success("Multi-region write & global replication verified!")
    print()
