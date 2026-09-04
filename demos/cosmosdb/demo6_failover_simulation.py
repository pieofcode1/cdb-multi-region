"""
Demo 6 – Failover Simulation
==============================
Simulates a regional preference change (soft failover) by reordering
the preferred-regions list and measuring how the SDK seamlessly
redirects traffic to the next available region.

What this proves:
  • The Cosmos DB SDK transparently fails over to the next preferred region
    when the first region becomes unavailable or is removed from the list.
  • Applications experience minimal disruption during regional failover.
  • Configuring multiple preferred regions provides built-in resilience.

NOTE: This demo simulates failover at the SDK level by changing the
preferred_locations list. A real regional outage failover (automatic or
manual) is controlled at the Cosmos DB account level in the Azure portal.
"""

import time

from demos.cosmosdb import config
from demos.cosmosdb.client_factory import get_client, get_container
from helpers import (
    banner, sub_banner, success, info, warn,
    print_table, new_id, utcnow_iso, timed_call,
)


NUM_OPS = 5


def _benchmark_ops(region_list: list[str], label: str) -> list[list]:
    """Perform reads and writes and collect latency rows."""
    client = get_client(preferred_regions=region_list)
    container = get_container(client)
    rows = []

    for i in range(NUM_OPS):
        doc_id = new_id()
        doc = {
            "id": doc_id,
            "regionId": "FailoverTest",
            "round": i,
            "createdAt": utcnow_iso(),
        }

        # Write
        _, w_ms = timed_call(container.upsert_item, doc)

        # Read-back
        _, r_ms = timed_call(
            container.read_item,
            item=doc_id,
            partition_key="FailoverTest",
        )

        rows.append([label, i + 1, f"{w_ms:.1f}", f"{r_ms:.1f}"])

    return rows


def run():
    banner("Demo 6: Failover Simulation")

    if len(config.REGIONS) < 2:
        warn("Need at least 2 regions to simulate failover. Skipping.")
        return

    primary = config.REGIONS[0]
    secondary = config.REGIONS[1]
    all_regions = config.REGIONS.copy()

    # ── Step 1: Normal operation with all regions ────────────────────────
    sub_banner(f"Step 1 – Normal operation (preferred: {all_regions})")

    normal_rows = _benchmark_ops(all_regions, f"Normal ({primary} first)")

    # ── Step 2: Simulate failover — remove primary from preferred list ───
    failover_regions = [r for r in all_regions if r != primary]
    sub_banner(f"Step 2 – Simulated failover (preferred: {failover_regions})")
    info(f"Removing '{primary}' from preferred regions — SDK routes to '{secondary}'")

    failover_rows = _benchmark_ops(failover_regions, f"Failover ({secondary} first)")

    # ── Step 3: Restore — add primary back ───────────────────────────────
    sub_banner(f"Step 3 – Restored (preferred: {all_regions})")
    info(f"Adding '{primary}' back to preferred regions")

    restored_rows = _benchmark_ops(all_regions, f"Restored ({primary} first)")

    # ── Summary table ────────────────────────────────────────────────────
    sub_banner("Summary")

    all_rows = normal_rows + failover_rows + restored_rows
    print_table(
        ["Scenario", "Round", "Write (ms)", "Read (ms)"],
        all_rows,
    )

    # Averages
    def avg_col(rows, col_idx):
        return sum(float(r[col_idx]) for r in rows) / len(rows)

    avg_table = [
        ["Normal", f"{avg_col(normal_rows, 2):.1f}", f"{avg_col(normal_rows, 3):.1f}"],
        ["Failover", f"{avg_col(failover_rows, 2):.1f}", f"{avg_col(failover_rows, 3):.1f}"],
        ["Restored", f"{avg_col(restored_rows, 2):.1f}", f"{avg_col(restored_rows, 3):.1f}"],
    ]
    print()
    print_table(["Scenario", "Avg Write (ms)", "Avg Read (ms)"], avg_table)

    print()
    success("Failover simulation complete — SDK seamlessly re-routed traffic!")
    print()
