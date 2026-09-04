"""
Demo 3 – Latency Comparison (Read & Write)
============================================
Performs multiple read and write operations against each region and
presents a side-by-side latency comparison table.

What this proves:
  • Write latency is lowest when the client's preferred region matches
    a nearby write region.
  • Read latency follows the same pattern, with local reads being fastest.
  • Multi-region write accounts allow low-latency writes from every region.
"""

from demos.cosmosdb import config
from demos.cosmosdb.client_factory import get_client, get_container
from helpers import (
    banner, sub_banner, success, info,
    print_table, new_id, utcnow_iso, timed_call,
)

NUM_ITERATIONS = 5


def _write_benchmark(region: str) -> dict:
    """Run NUM_ITERATIONS writes and return stats."""
    client = get_client(preferred_regions=[region])
    container = get_container(client)
    latencies = []

    for i in range(NUM_ITERATIONS):
        doc = {
            "id": new_id(),
            "regionId": region.replace(" ", ""),
            "type": "latency-bench-write",
            "iteration": i,
            "createdAt": utcnow_iso(),
        }
        _, ms = timed_call(container.upsert_item, doc)
        latencies.append(ms)

    return {
        "avg": sum(latencies) / len(latencies),
        "min": min(latencies),
        "max": max(latencies),
        "p50": sorted(latencies)[len(latencies) // 2],
    }


def _read_benchmark(region: str, doc_id: str, partition_key: str) -> dict:
    """Run NUM_ITERATIONS point-reads and return stats."""
    client = get_client(preferred_regions=[region])
    container = get_container(client)
    latencies = []

    for _ in range(NUM_ITERATIONS):
        _, ms = timed_call(
            container.read_item, item=doc_id, partition_key=partition_key,
        )
        latencies.append(ms)

    return {
        "avg": sum(latencies) / len(latencies),
        "min": min(latencies),
        "max": max(latencies),
        "p50": sorted(latencies)[len(latencies) // 2],
    }


def run():
    banner("Demo 3: Latency Comparison (Read & Write)")

    # ── Write benchmark ──────────────────────────────────────────────────
    sub_banner(f"Write latency ({NUM_ITERATIONS} iterations per region)")

    write_rows = []
    for region in config.REGIONS:
        info(f"Benchmarking writes from {region}…")
        stats = _write_benchmark(region)
        write_rows.append([
            region,
            f"{stats['avg']:.1f}",
            f"{stats['min']:.1f}",
            f"{stats['max']:.1f}",
            f"{stats['p50']:.1f}",
        ])
    print_table(["Region", "Avg (ms)", "Min (ms)", "Max (ms)", "P50 (ms)"], write_rows)

    # ── Insert a probe doc for read benchmark ────────────────────────────
    sub_banner(f"Read latency ({NUM_ITERATIONS} iterations per region)")

    client = get_client(preferred_regions=[config.PRIMARY_REGION])
    container = get_container(client)
    probe_id = new_id()
    probe = {
        "id": probe_id,
        "regionId": "LatencyBench",
        "type": "latency-bench-read",
        "createdAt": utcnow_iso(),
    }
    container.upsert_item(probe)

    import time
    info("Waiting 2 seconds for replication…")
    time.sleep(2)

    read_rows = []
    for region in config.REGIONS:
        info(f"Benchmarking reads from {region}…")
        stats = _read_benchmark(region, probe_id, "LatencyBench")
        read_rows.append([
            region,
            f"{stats['avg']:.1f}",
            f"{stats['min']:.1f}",
            f"{stats['max']:.1f}",
            f"{stats['p50']:.1f}",
        ])
    print_table(["Region", "Avg (ms)", "Min (ms)", "Max (ms)", "P50 (ms)"], read_rows)

    print()
    success("Latency comparison complete!")
    print()
