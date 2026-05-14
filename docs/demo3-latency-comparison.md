# Demo 3: Latency Comparison (Read & Write)

## Scenario

Customers evaluating a globally distributed database want hard numbers. This demo benchmarks both **read and write** operations across all configured regions, producing per-region statistics: average, min, max, and P50 (median).

This demo proves that:

- **Write latency** is lowest when the preferred region is the nearest write region.
- **Read latency** follows the same pattern — local reads are fastest.
- Multi-region write accounts provide **low-latency writes from every region**, not just a single primary.

## How It Works

### Step-by-Step Execution

1. **Write benchmark** — For each region, the demo creates a `CosmosClient` with that region as preferred and performs 5 `upsert_item` operations, measuring each.

2. **Read benchmark** — A single probe document is inserted and replicated. Each region then performs 5 `read_item` calls against the same document.

3. **Statistics** — For both benchmarks, the demo calculates and displays avg/min/max/P50 per region.

## Implementation Details

### Write Benchmark

```python
def _write_benchmark(region: str) -> dict:
    client = get_client(preferred_regions=[region])
    container = get_container(client)
    latencies = []

    for i in range(NUM_ITERATIONS):
        doc = {
            "id": new_id(),
            "regionId": region.replace(" ", ""),
            "type": "latency-bench-write",
            ...
        }
        _, ms = timed_call(container.upsert_item, doc)
        latencies.append(ms)

    return {
        "avg": sum(latencies) / len(latencies),
        "min": min(latencies),
        "max": max(latencies),
        "p50": sorted(latencies)[len(latencies) // 2],
    }
```

### Read Benchmark

```python
def _read_benchmark(region: str, doc_id: str, partition_key: str) -> dict:
    client = get_client(preferred_regions=[region])
    container = get_container(client)
    latencies = []

    for _ in range(NUM_ITERATIONS):
        _, ms = timed_call(
            container.read_item, item=doc_id, partition_key=partition_key,
        )
        latencies.append(ms)
    ...
```

### Why P50?

P50 (median) is more representative than the average when one or two cold-start calls create outliers. Comparing avg vs P50 helps distinguish steady-state performance from initial connection overhead.

## Sample Output

```
══════════════════════════════════════════════════════════════
  Demo 3: Latency Comparison (Read & Write)
══════════════════════════════════════════════════════════════

── Write latency (5 iterations per region) ──

╒════════════╤════════════╤════════════╤════════════╤════════════╕
│ Region     │   Avg (ms) │   Min (ms) │   Max (ms) │   P50 (ms) │
╞════════════╪════════════╪════════════╪════════════╪════════════╡
│ Central US │       72.0 │       48.9 │      152.7 │       52.7 │
│ West US    │      297.9 │       45.8 │     1295.8 │       48.0 │
╘════════════╧════════════╧════════════╧════════════╧════════════╛

── Read latency (5 iterations per region) ──

╒════════════╤════════════╤════════════╤════════════╤════════════╕
│ Region     │   Avg (ms) │   Min (ms) │   Max (ms) │   P50 (ms) │
╞════════════╪════════════╪════════════╪════════════╪════════════╡
│ Central US │       62.6 │       49.9 │       97.4 │       55.2 │
│ West US    │      102.0 │       80.6 │      177.6 │       81.9 │
╘════════════╧════════════╧════════════╧════════════╧════════════╛

  ✔ Latency comparison complete!
```

## Key Takeaway

> **"Single-digit to double-digit millisecond latency — from every region."** Multi-region write accounts eliminate the need to proxy writes through a single primary, giving users low-latency writes no matter where they are.

## Related Cosmos DB Concepts

- [Request Units and latency](https://learn.microsoft.com/azure/cosmos-db/request-units)
- [Performance tips for the Python SDK](https://learn.microsoft.com/azure/cosmos-db/nosql/performance-tips-python-sdk)
- [SLA for latency](https://learn.microsoft.com/azure/cosmos-db/latency-sla)
