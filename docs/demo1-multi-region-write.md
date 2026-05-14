# Demo 1: Multi-Region Write

## Scenario

In a globally distributed application, users from different geographic locations need to write data with low latency. Azure Cosmos DB's **multi-region write** capability allows every configured region to accept writes — there is no single "write master" bottleneck.

This demo proves that:

- Writes succeed when sent to **any** configured region.
- Data written in one region is **automatically replicated** to all other regions.
- Each document is globally readable within seconds of being written.

## How It Works

### Architecture

```
┌──────────────┐         ┌──────────────┐
│  SDK Client   │         │  SDK Client   │
│  preferred:   │         │  preferred:   │
│  Central US   │         │  West US      │
└──────┬───────┘         └──────┬───────┘
       │  write                  │  write
       ▼                         ▼
┌──────────────┐         ┌──────────────┐
│  Central US   │◄───────►│  West US      │
│  (Replica)    │  async   │  (Replica)    │
│               │  replic. │               │
└──────────────┘         └──────────────┘
```

### Step-by-Step Execution

1. **Write from each region** — The demo creates a separate `CosmosClient` per region, each with a different `preferred_locations` setting. It writes one order document from each region.

2. **Cross-region read verification** — After writing, the demo reads every document back from **every** region to confirm global replication. A table shows the source region, read region, latency, and status.

## Implementation Details

### Client Creation per Region

```python
for region in config.REGIONS:
    client = get_client(preferred_regions=[region])
    container = get_container(client)
    order = _build_order(region, idx)
    container.upsert_item(order)
```

The `get_client()` factory caches a singleton `CosmosClient` per unique preferred-region list, following the SDK best practice of reusing clients.

### Document Structure

Each order document includes:

| Field | Purpose |
|-------|---------|
| `id` | Unique UUID |
| `regionId` | Partition key — derived from the region name |
| `product` | Human-readable label (e.g., `Widget-CE-000`) |
| `sourceRegion` | Records which region the write was sent to |
| `createdAt` | ISO 8601 timestamp |

### Cross-Region Read

```python
for order in written_items:
    for region in config.REGIONS:
        client = get_client(preferred_regions=[region])
        container = get_container(client)
        result = container.read_item(
            item=order["id"],
            partition_key=order["regionId"],
        )
```

## Sample Output

```
══════════════════════════════════════════════════════════════
  Demo 1: Multi-Region Write
══════════════════════════════════════════════════════════════

── Step 1 – Write orders from each preferred region ──

  ℹ Writing order from preferred region: Central US
  ✔ Written  id=abc12345…  product=Widget-CE-000  latency=933.6 ms
  ℹ Writing order from preferred region: West US
  ✔ Written  id=def67890…  product=Widget-WE-001  latency=1312.6 ms

── Step 2 – Verify reads from every region ──

╒═══════════════╤════════════╤════════════╤═════════╤══════════╕
│ Product       │ Written In │ Read From  │ Latency │ Status   │
╞═══════════════╪════════════╪════════════╪═════════╪══════════╡
│ Widget-CE-000 │ Central US │ Central US │ 95.3 ms │ ✔ found  │
│ Widget-CE-000 │ Central US │ West US    │ 197.6ms │ ✔ found  │
│ Widget-WE-001 │ West US    │ Central US │ 56.1 ms │ ✔ found  │
│ Widget-WE-001 │ West US    │ West US    │ 81.6 ms │ ✔ found  │
╘═══════════════╧════════════╧════════════╧═════════╧══════════╛

  ✔ Multi-region write & global replication verified!
```

## Key Takeaway

> **"Write anywhere, read everywhere."** With multi-region writes enabled, Azure Cosmos DB accepts writes in any region and transparently replicates data across all regions — no application-level synchronisation required.

## Related Cosmos DB Concepts

- [Multi-region writes](https://learn.microsoft.com/azure/cosmos-db/how-to-multi-master)
- [Global distribution](https://learn.microsoft.com/azure/cosmos-db/distribute-data-globally)
- [Preferred locations in the SDK](https://learn.microsoft.com/azure/cosmos-db/nosql/how-to-multi-master)
