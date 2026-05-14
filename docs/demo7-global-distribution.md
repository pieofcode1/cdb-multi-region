# Demo 7: Global Data Distribution & Verification

## Scenario

When data is globally distributed, you need confidence that **every region sees the same data**. This demo performs a bulk insert and then runs aggregate queries (COUNT and SUM) from every region to verify identical results.

This demo proves that:

- Data written once is available across **all** configured regions.
- Cross-region queries return **identical results**.
- Aggregate queries (COUNT, SUM) produce the **same values** regardless of which region executes them.

## How It Works

### Architecture

```
┌────────────────────────┐
│   Bulk Insert (20 docs)│
│   via Primary Region   │
└───────────┬────────────┘
            │ replicated
   ┌────────┴────────┐
   ▼                 ▼
┌──────────┐   ┌──────────┐
│Central US│   │ West US  │
│COUNT = 20│   │COUNT = 20│
│SUM = $X  │   │SUM = $X  │
└──────────┘   └──────────┘
    ✔ identical    ✔ identical
```

### Step-by-Step Execution

1. **Bulk insert** — 20 order documents are generated with random products, quantities, and prices, then inserted via the primary region. Total and per-item insert latency are reported.

2. **COUNT & SUM queries** — After a 4-second replication pause, each region executes:
   - `SELECT VALUE COUNT(1) FROM c WHERE c.regionId = 'GlobalDist'`
   - `SELECT VALUE SUM(c.price) FROM c WHERE c.regionId = 'GlobalDist'`

   Results are compared to verify all regions return the same values.

3. **Sample items** — The first 3 items (ordered by `orderId`) are displayed from each region to visually confirm data consistency.

## Implementation Details

### Order Generation

```python
def _generate_orders(n: int) -> list[dict]:
    products = ["Laptop", "Tablet", "Phone", "Monitor", "Keyboard", "Mouse", "Headset"]
    orders = []
    for i in range(n):
        orders.append({
            "id": new_id(),
            "regionId": "GlobalDist",
            "orderId": f"ORD-{i + 1:04d}",
            "product": random.choice(products),
            "quantity": random.randint(1, 50),
            "price": round(random.uniform(9.99, 999.99), 2),
            "status": random.choice(["created", "shipped", "delivered"]),
            "createdAt": utcnow_iso(),
        })
    return orders
```

### Aggregate Queries

```python
count_query = "SELECT VALUE COUNT(1) FROM c WHERE c.regionId = 'GlobalDist'"
sum_query   = "SELECT VALUE SUM(c.price) FROM c WHERE c.regionId = 'GlobalDist'"

for region in config.REGIONS:
    client = get_client(preferred_regions=[region])
    container = get_container(client)

    count_result = list(container.query_items(
        query=count_query, enable_cross_partition_query=True
    ))
    sum_result = list(container.query_items(
        query=sum_query, enable_cross_partition_query=True
    ))
```

### Replication Verification

```python
counts = [row[1] for row in query_rows]
if len(set(counts)) == 1:
    success(f"All regions return count={counts[0]} — data is fully replicated!")
else:
    warn("Counts differ — replication may still be in progress.")
```

### Cross-Partition Queries

The queries use `enable_cross_partition_query=True` because this demo uses a single partition key value (`GlobalDist`) — but the SDK needs this flag when the query doesn't filter on the partition key explicitly in the WHERE clause, or when the container's data spans multiple logical partitions.

## Sample Output

```
══════════════════════════════════════════════════════════════
  Demo 7: Global Data Distribution & Verification
══════════════════════════════════════════════════════════════

── Step 1 – Bulk insert 20 orders via primary region ──

  ✔ Inserted 20 orders in 1869 ms total (avg 93.4 ms each)

── Step 2 – COUNT & SUM queries from every region ──

╒════════════╤═════════╤══════════════╤══════════════╤══════════╕
│ Region     │   COUNT │ SUM(price)   │   Count (ms) │ Sum (ms) │
╞════════════╪═════════╪══════════════╪══════════════╪══════════╡
│ Central US │      20 │ $10,035.66   │        218.5 │    151.8 │
│ West US    │      20 │ $10,035.66   │       1610.4 │    247.7 │
╘════════════╧═════════╧══════════════╧══════════════╧══════════╛

  ✔ All 2 regions return count=20 — data is fully replicated!

── Step 3 – Sample items from each region (first 3) ──

╒═══════════╤═══════════╤═════════╤══════════╕
│ OrderId   │ Product   │ Price   │ Status   │
╞═══════════╪═══════════╪═════════╪══════════╡
│ ORD-0001  │ Laptop    │ $856.34 │ shipped  │
│ ORD-0002  │ Monitor   │ $271.29 │ shipped  │
│ ORD-0003  │ Tablet    │ $729.20 │ shipped  │
╘═══════════╧═══════════╧═════════╧══════════╛

  ✔ Global data distribution verified across all regions!
```

## Key Takeaway

> **"Write once, query anywhere — identical results."** Cosmos DB guarantees that all regions have the same data. Aggregate queries return matching results from every replica, giving you confidence in data integrity across the globe.

## Related Cosmos DB Concepts

- [Global distribution](https://learn.microsoft.com/azure/cosmos-db/distribute-data-globally)
- [SQL query in Azure Cosmos DB](https://learn.microsoft.com/azure/cosmos-db/nosql/query/getting-started)
- [99.999% availability SLA](https://learn.microsoft.com/azure/cosmos-db/high-availability)
