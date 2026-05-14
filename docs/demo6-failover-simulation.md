# Demo 6: Failover Simulation

## Scenario

Regional outages happen. A mission-critical application needs to continue operating even when one region goes down. The Azure Cosmos DB SDK supports **automatic failover** by maintaining a list of preferred regions and transparently routing traffic to the next available region.

This demo proves that:

- The SDK **seamlessly re-routes** traffic when the primary region is removed from the preferred list.
- Applications experience **minimal disruption** — only the first request to a new endpoint has elevated latency.
- Adding the primary region back **restores original routing** without restarting the application.

## How It Works

### Architecture

```
  ┌─ Step 1: Normal ──────────────────────────────────────────┐
  │  preferred: [Central US, West US]                          │
  │  SDK routes to → Central US                                │
  └────────────────────────────────────────────────────────────┘

  ┌─ Step 2: Failover ────────────────────────────────────────┐
  │  preferred: [West US]                                      │
  │  Central US removed → SDK routes to → West US              │
  └────────────────────────────────────────────────────────────┘

  ┌─ Step 3: Restored ────────────────────────────────────────┐
  │  preferred: [Central US, West US]                          │
  │  Central US added back → SDK routes to → Central US        │
  └────────────────────────────────────────────────────────────┘
```

### Step-by-Step Execution

1. **Normal operation** — A `CosmosClient` is created with all regions in the preferred list. 5 rounds of write + read are benchmarked.

2. **Simulated failover** — A new `CosmosClient` is created with the primary region **removed** from the preferred list. The SDK now routes to the secondary. 5 more rounds are benchmarked.

3. **Restored** — A new `CosmosClient` is created with all regions back in the preferred list. 5 final rounds are benchmarked.

4. **Summary** — Average latencies for all three phases are compared side-by-side.

## Implementation Details

### Benchmark Function

```python
def _benchmark_ops(region_list: list[str], label: str) -> list[list]:
    client = get_client(preferred_regions=region_list)
    container = get_container(client)
    rows = []

    for i in range(NUM_OPS):
        doc = { "id": new_id(), "regionId": "FailoverTest", ... }
        _, w_ms = timed_call(container.upsert_item, doc)
        _, r_ms = timed_call(container.read_item, item=doc["id"], ...)
        rows.append([label, i + 1, f"{w_ms:.1f}", f"{r_ms:.1f}"])
    return rows
```

### Simulating Failover

```python
# Remove the primary from the preferred list
failover_regions = [r for r in all_regions if r != primary]
failover_rows = _benchmark_ops(failover_regions, "Failover")
```

> **Note:** This demo simulates failover at the **SDK level** by changing the preferred-regions list. In a real outage, Azure Cosmos DB performs automatic failover at the account level — the SDK detects unavailable endpoints and re-routes transparently.

### What to Watch For

| Metric | Normal | Failover (round 1) | Failover (steady) | Restored |
|--------|--------|---------------------|-------------------|----------|
| Write latency | Low | Elevated (new connection) | Comparable | Low |
| Read latency | Low | Slightly elevated | Slightly higher (farther region) | Low |

The first request after failover is typically slower due to TCP/TLS connection establishment to the new regional endpoint.

## Sample Output

```
══════════════════════════════════════════════════════════════
  Demo 6: Failover Simulation
══════════════════════════════════════════════════════════════

── Summary ──

╒════════════╤══════════════════╤═════════════════╕
│ Scenario   │   Avg Write (ms) │   Avg Read (ms) │
╞════════════╪══════════════════╪═════════════════╡
│ Normal     │             67.0 │            68.2 │
│ Failover   │            290.8 │           111.2 │
│ Restored   │             47.5 │            88.7 │
╘════════════╧══════════════════╧═════════════════╛

  ✔ Failover simulation complete — SDK seamlessly re-routed traffic!
```

## Key Takeaway

> **"Zero-downtime failover."** The Cosmos DB SDK transparently re-routes requests to the next preferred region when one becomes unavailable. Applications continue operating with minimal latency impact — no restarts, no code changes, no manual DNS updates.

## Real-World Failover

In production, Azure Cosmos DB supports:

- **Automatic failover** — Azure detects a regional outage and promotes a secondary to primary.
- **Manual failover** — You can trigger a failover via the portal or CLI for planned maintenance.
- **Service-managed failover** — Cosmos DB handles everything; applications using the SDK with multiple preferred regions don't need any changes.

## Related Cosmos DB Concepts

- [Automatic failover](https://learn.microsoft.com/azure/cosmos-db/high-availability#multi-region-accounts-with-a-single-write-region-single-write-region)
- [Manual failover](https://learn.microsoft.com/azure/cosmos-db/how-to-manage-database-account#perform-manual-failover-on-an-azure-cosmos-db-account)
- [High availability in Cosmos DB](https://learn.microsoft.com/azure/cosmos-db/high-availability)
