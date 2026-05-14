# Demo 2: Regional Read Routing

## Scenario

When an application has users distributed across multiple geographies, reads should be served from the **closest** region to minimise latency. The Azure Cosmos DB SDK's `preferred_locations` setting controls which replica the SDK routes reads to.

This demo proves that:

- The SDK **respects** the `preferred_locations` setting.
- Reads from the nearest (preferred) region have **measurably lower latency**.
- You can programmatically control which region serves a request.

## How It Works

### Architecture

```
             ┌──────────────┐
             │ Probe Document│
             │ inserted via  │
             │ Primary Region│
             └──────┬───────┘
                    │ replicated
          ┌─────────┴─────────┐
          ▼                   ▼
   ┌─────────────┐    ┌─────────────┐
   │  Central US  │    │   West US   │
   │  5x reads    │    │  5x reads   │
   │  avg: 66 ms  │    │  avg: 352ms │
   └─────────────┘    └─────────────┘
```

### Step-by-Step Execution

1. **Insert a probe document** — A single reference document is written via the primary region. A 2-second pause allows replication to complete.

2. **Read from each region 5 times** — A separate `CosmosClient` is created per region with that region set as the sole preferred location. The same document is read 5 times to capture average, minimum, and maximum latency.

3. **Compare latency** — Results are displayed side-by-side, showing that reads from the closer region are faster.

## Implementation Details

### Probe Document

```python
doc = {
    "id": doc_id,
    "regionId": "ReadRouting",
    "label": "routing-probe",
    "createdAt": utcnow_iso(),
}
container.upsert_item(doc)
```

### Latency Measurement Loop

```python
for region in config.REGIONS:
    client = get_client(preferred_regions=[region])
    container = get_container(client)

    latencies = []
    for _ in range(5):
        _, ms = timed_call(
            container.read_item,
            item=doc_id,
            partition_key="ReadRouting",
        )
        latencies.append(ms)
```

The `timed_call()` helper wraps any callable and returns `(result, elapsed_ms)` using `time.perf_counter()` for high-resolution timing.

### Why 5 Iterations?

The first call to a new regional endpoint may include connection establishment overhead (TCP + TLS handshake). Running 5 iterations shows both the cold-start cost and the steady-state latency.

## Sample Output

```
══════════════════════════════════════════════════════════════
  Demo 2: Regional Read Routing
══════════════════════════════════════════════════════════════

── Step 1 – Insert reference document via primary region ──

  ✔ Inserted probe document id=710ecaf5…
  ℹ Waiting 2 seconds for global replication…

── Step 2 – Read the same document from each region (5 iterations avg) ──

╒════════════════════╤════════════╤════════════╤════════════╕
│ Preferred Region   │   Avg (ms) │   Min (ms) │   Max (ms) │
╞════════════════════╪════════════╪════════════╪════════════╡
│ Central US         │       66.1 │       52.8 │      105.6 │
│ West US            │      351.7 │       83.3 │     1325.7 │
╘════════════════════╧════════════╧════════════╧════════════╛

  ✔ Read routing demo complete – lower latency for nearer regions!
```

## Key Takeaway

> **"Route reads to the nearest region for the lowest latency."** By setting `preferred_locations` on the SDK client, your application automatically routes reads to the closest available replica — no load balancer or DNS trickery needed.

## Related Cosmos DB Concepts

- [Configure preferred regions](https://learn.microsoft.com/azure/cosmos-db/nosql/how-to-multi-master#configure-the-clients)
- [Read from the nearest region](https://learn.microsoft.com/azure/cosmos-db/distribute-data-globally#configure-clients-for-multi-homing)
