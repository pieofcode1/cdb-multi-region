"""
Demo 5 – Consistency Levels
============================
Shows the observable behaviour of different consistency levels by
writing a document and immediately reading it from a remote region.

What this proves:
  • **Strong** – immediately consistent read from any region (highest latency).
  • **Bounded Staleness** – guaranteed to be within a staleness window.
  • **Session** – read-your-own-writes within a session; other sessions may
    see stale data briefly.
  • **Eventual** – fastest reads, but may return stale data right after a write.

NOTE: Changing the account-level consistency requires portal/CLI — this demo
reads the current level and explains what would happen at each level, then
demonstrates the observable behaviour with the *current* account setting.
"""

import time

from demos.cosmosdb import config
from demos.cosmosdb.client_factory import get_client, get_container
from helpers import (
    banner, sub_banner, success, info, warn,
    print_table, new_id, utcnow_iso, timed_call,
)


_CONSISTENCY_EXPLAINER = {
    "Strong": (
        "All regions return the latest committed write. "
        "Highest latency because the write must replicate before acknowledgement."
    ),
    "BoundedStaleness": (
        "Reads may lag behind writes by at most K versions or T seconds. "
        "Good balance of consistency and availability."
    ),
    "Session": (
        "Within the same session, reads always reflect writes (read-your-own-writes). "
        "Other sessions may briefly see older data."
    ),
    "ConsistentPrefix": (
        "Reads never see out-of-order writes, but may be slightly stale. "
        "Guarantees ordering consistency."
    ),
    "Eventual": (
        "Fastest reads with the lowest latency, but no ordering or freshness "
        "guarantees. Data converges eventually."
    ),
}


def run():
    banner("Demo 5: Consistency Levels")

    # ── Step 1: Show the account's current consistency ───────────────────
    sub_banner("Step 1 – Account default consistency level")

    client = get_client()
    try:
        account_props = client.get_database_account()
        current_level = account_props.ConsistencyPolicy.get(
            "defaultConsistencyLevel", "Unknown"
        )
    except Exception:
        current_level = "Session"  # safe fallback
        warn("Could not read account properties; assuming Session consistency.")

    success(f"Account default consistency: {current_level}")
    if current_level in _CONSISTENCY_EXPLAINER:
        info(_CONSISTENCY_EXPLAINER[current_level])

    # ── Step 2: Explain all levels ───────────────────────────────────────
    sub_banner("Step 2 – Consistency level reference")

    rows = []
    for level, desc in _CONSISTENCY_EXPLAINER.items():
        marker = "  ◄ current" if level == current_level else ""
        rows.append([level + marker, desc])
    print_table(["Level", "Behaviour"], rows)

    # ── Step 3: Write-then-read freshness test ───────────────────────────
    sub_banner("Step 3 – Write-then-immediate-read freshness test")

    if len(config.REGIONS) < 2:
        warn("Need ≥ 2 regions for this test. Skipping.")
        return

    write_region = config.REGIONS[0]
    read_region = config.REGIONS[-1]  # furthest region

    info(f"Write region: {write_region}")
    info(f"Read  region: {read_region}")

    writer_client = get_client(preferred_regions=[write_region])
    writer_container = get_container(writer_client)

    reader_client = get_client(preferred_regions=[read_region])
    reader_container = get_container(reader_client)

    results = []
    num_rounds = 5

    for i in range(num_rounds):
        doc_id = new_id()
        doc = {
            "id": doc_id,
            "regionId": "ConsistencyTest",
            "round": i,
            "value": f"round-{i}",
            "createdAt": utcnow_iso(),
        }

        # Write
        _, write_ms = timed_call(writer_container.upsert_item, doc)

        # Immediate read from remote region (no delay)
        found = False
        read_ms = 0.0
        try:
            _, read_ms = timed_call(
                reader_container.read_item,
                item=doc_id,
                partition_key="ConsistencyTest",
            )
            found = True
        except Exception:
            found = False

        results.append([
            i + 1,
            f"{write_ms:.1f}",
            f"{read_ms:.1f}" if found else "—",
            "✔ yes" if found else "✘ not yet",
        ])

    print_table(
        ["Round", "Write (ms)", "Read (ms)", "Immediately Visible?"],
        results,
    )

    print()
    if current_level in ("Strong", "BoundedStaleness"):
        success(f"With {current_level} consistency, all reads should return fresh data.")
    else:
        info(
            f"With {current_level} consistency, some reads may not immediately "
            f"reflect the write — this is expected behaviour."
        )
    print()
