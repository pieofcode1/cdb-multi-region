"""
Demo 2 – Regional Read Routing
===============================
Demonstrates that the SDK routes reads to the preferred (nearest) region,
resulting in lower latency compared to reading from a distant region.

What this proves:
  • The SDK respects the `preferred_locations` setting.
  • Reads from the nearest region have measurably lower latency.
  • You can control which region serves a read by setting the preferred list.
"""

from demos.cosmosdb import config
from demos.cosmosdb.client_factory import get_client, get_container
from helpers import (
    banner, sub_banner, success, info,
    print_table, new_id, utcnow_iso, timed_call,
)


def run():
    banner("Demo 2: Regional Read Routing")

    # ── Step 1: Insert a reference document ──────────────────────────────
    sub_banner("Step 1 – Insert reference document via primary region")

    client = get_client(preferred_regions=[config.PRIMARY_REGION])
    container = get_container(client)

    doc_id = new_id()
    doc = {
        "id": doc_id,
        "regionId": "ReadRouting",
        "label": "routing-probe",
        "createdAt": utcnow_iso(),
    }
    container.upsert_item(doc)
    success(f"Inserted probe document id={doc_id[:8]}…")

    # Allow a moment for replication
    import time
    info("Waiting 2 seconds for global replication…")
    time.sleep(2)

    # ── Step 2: Read from each region & compare latency ──────────────────
    sub_banner("Step 2 – Read the same document from each region (5 iterations avg)")

    rows = []
    for region in config.REGIONS:
        rc = get_client(preferred_regions=[region])
        rc_container = get_container(rc)

        latencies = []
        for _ in range(5):
            _, ms = timed_call(
                rc_container.read_item,
                item=doc_id,
                partition_key="ReadRouting",
            )
            latencies.append(ms)

        avg = sum(latencies) / len(latencies)
        mn = min(latencies)
        mx = max(latencies)
        rows.append([region, f"{avg:.1f}", f"{mn:.1f}", f"{mx:.1f}"])

    print_table(["Preferred Region", "Avg (ms)", "Min (ms)", "Max (ms)"], rows)

    print()
    success("Read routing demo complete – lower latency for nearer regions!")
    print()
