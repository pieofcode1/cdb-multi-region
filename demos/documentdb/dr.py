"""Azure DocumentDB active-passive cross-region demo scenarios."""

from __future__ import annotations

import os
import subprocess
import time
from statistics import mean
from typing import Callable

from pymongo.errors import PyMongoError

from demos.documentdb.client_factory import get_collection, get_documentdb_client
from demos.documentdb.config import load_documentdb_config
from helpers import banner, info, new_id, print_table, sub_banner, success, timed_call, utcnow_iso, warn

__all__ = ["DEMOS", "run_all"]

REPLICATION_TIMEOUT_SECONDS = 120
READ_ITERATIONS = 5


def _probe() -> dict[str, object]:
    return {
        "_id": new_id(),
        "regionId": "DocumentDbDr",
        "type": "documentdb-dr-probe",
        "amount": 42.0,
        "createdAt": utcnow_iso(),
    }


def _wait_for_replica(document_id: str) -> tuple[dict[str, object], float]:
    collection = get_collection("replica")
    started = time.perf_counter()
    deadline = started + REPLICATION_TIMEOUT_SECONDS
    while time.perf_counter() < deadline:
        document = collection.find_one({"_id": document_id})
        if document:
            return document, (time.perf_counter() - started) * 1000
        time.sleep(1)
    raise TimeoutError(
        f"Document {document_id} did not reach the replica within "
        f"{REPLICATION_TIMEOUT_SECONDS} seconds"
    )


def run_write_and_replication() -> None:
    """Write through the global endpoint and prove asynchronous replication."""
    banner("Azure DocumentDB Demo 1: Write and Cross-Region Replication")
    config = load_documentdb_config()
    document = _probe()

    sub_banner("Write through the global read-write endpoint")
    _, write_ms = timed_call(get_collection("global").insert_one, document)
    success(f"Wrote {document['_id']} to {config.primary_cluster} in {write_ms:.1f} ms")

    sub_banner("Observe the document on the read-only replica")
    _, replication_ms = _wait_for_replica(str(document["_id"]))
    success(
        f"Replica {config.replica_cluster} converged in {replication_ms:.1f} ms"
    )
    info("Azure DocumentDB replication is asynchronous; observed lag varies by workload and distance.")


def run_regional_reads() -> None:
    """Compare point-read latency through each cluster's self endpoint."""
    banner("Azure DocumentDB Demo 2: Regional Read Routing and Latency")
    document = _probe()
    get_collection("global").insert_one(document)
    _wait_for_replica(str(document["_id"]))

    rows: list[list[str]] = []
    for endpoint in ("primary", "replica"):
        latencies = []
        collection = get_collection(endpoint)
        for _ in range(READ_ITERATIONS):
            _, elapsed_ms = timed_call(collection.find_one, {"_id": document["_id"]})
            latencies.append(elapsed_ms)
        rows.append(
            [
                endpoint.title(),
                f"{mean(latencies):.1f}",
                f"{min(latencies):.1f}",
                f"{max(latencies):.1f}",
            ]
        )
    print_table(["Endpoint", "Average (ms)", "Minimum (ms)", "Maximum (ms)"], rows)
    success("Both regional endpoints returned the replicated document.")


def run_distribution_verification() -> None:
    """Compare filtered counts and totals on primary and replica clusters."""
    banner("Azure DocumentDB Demo 3: Distribution Verification")
    batch = [_probe() for _ in range(20)]
    primary = get_collection("global")
    primary.insert_many(batch)
    _wait_for_replica(str(batch[-1]["_id"]))

    rows: list[list[object]] = []
    results: list[tuple[int, float]] = []
    pipeline = [
        {"$match": {"type": "documentdb-dr-probe"}},
        {"$group": {"_id": None, "count": {"$sum": 1}, "total": {"$sum": "$amount"}}},
    ]
    for endpoint in ("primary", "replica"):
        cursor = get_collection(endpoint).aggregate(pipeline)
        result, elapsed_ms = timed_call(list, cursor)
        aggregate = result[0] if result else {"count": 0, "total": 0.0}
        values = (int(aggregate["count"]), float(aggregate["total"]))
        results.append(values)
        rows.append([endpoint.title(), values[0], f"${values[1]:,.2f}", f"{elapsed_ms:.1f}"])

    print_table(["Endpoint", "Count", "Total", "Query (ms)"], rows)
    if len(set(results)) != 1:
        raise RuntimeError("Primary and replica aggregate results do not match")
    success("Primary and replica return identical aggregate results.")


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Set {name} before running the failover drill")
    return value


def run_failover_drill() -> None:
    """Promote the replica and prove writes continue through the global endpoint."""
    banner("Azure DocumentDB Demo 4: Active-Passive Failover")
    config = load_documentdb_config()
    subscription = _required_env("AZURE_SUBSCRIPTION_ID")
    tenant = _required_env("AZURE_TENANT_ID")
    resource_group = _required_env("AZURE_RESOURCE_GROUP")

    warning = (
        "Forced promotion can lose writes that have not reached the asynchronous replica. "
        f"It will make {config.replica_cluster} writable and {config.primary_cluster} read-only."
    )
    warn(warning)
    if input("Type PROMOTE to run the real failover: ").strip() != "PROMOTE":
        warn("Failover drill cancelled.")
        return

    account_result = subprocess.run(
        ["az", "account", "show", "--subscription", subscription, "--query", "tenantId", "-o", "tsv"],
        check=True,
        capture_output=True,
        text=True,
    )
    if account_result.stdout.strip() != tenant:
        raise RuntimeError("Azure CLI tenant does not match AZURE_TENANT_ID")

    sub_banner("Promote the secondary cluster")
    _, promotion_ms = timed_call(
        subprocess.run,
        [
            "az",
            "documentdb",
            "mongocluster",
            "replica",
            "promote",
            "--name",
            config.replica_cluster,
            "--resource-group",
            resource_group,
            "--source-cluster",
            config.primary_cluster,
            "--mode",
            "Switchover",
            "--promote-option",
            "Forced",
            "--yes",
        ],
        check=True,
    )
    get_documentdb_client.cache_clear()
    success(f"Promotion completed in {promotion_ms / 1000:.1f} seconds")

    sub_banner("Write through the stable global endpoint")
    document = _probe()
    get_collection("global").insert_one(document)
    success(f"Post-failover write succeeded: {document['_id']}")

    try:
        get_collection("primary").insert_one(_probe())
    except PyMongoError:
        success("The former primary rejects writes as expected.")
    else:
        warn("The former primary accepted a write; verify cluster replication roles.")


DEMOS: list[tuple[str, str, Callable[[], None]]] = [
    ("1", "Write and Cross-Region Replication", run_write_and_replication),
    ("2", "Regional Read Routing and Latency", run_regional_reads),
    ("3", "Distribution Verification", run_distribution_verification),
    ("4", "Real Active-Passive Failover", run_failover_drill),
]


def run_all() -> None:
    """Run all non-destructive DocumentDB scenarios."""
    for _, _, demo in DEMOS[:3]:
        demo()