# Demo 5: Consistency Levels

## Scenario

Azure Cosmos DB offers **five consistency levels** that let you trade off between read consistency, latency, availability, and throughput. Understanding these levels is critical for designing globally distributed applications.

This demo:

- Reports the **current account-level consistency setting**.
- Provides a reference table explaining all five levels.
- Performs a **write-then-immediate-read** freshness test across regions.

## The Five Consistency Levels

```
   Strongest ◄──────────────────────────────────► Weakest
   ┌────────┐ ┌─────────────────┐ ┌───────┐ ┌──────────────────┐ ┌────────┐
   │ Strong │ │BoundedStaleness │ │Session│ │ ConsistentPrefix │ │Eventual│
   └────────┘ └─────────────────┘ └───────┘ └──────────────────┘ └────────┘
   highest                                                        lowest
   latency                                                        latency
```

| Level | Guarantee | Trade-off |
|-------|-----------|-----------|
| **Strong** | All regions always return the latest committed write | Highest latency; write must replicate before acknowledgement |
| **Bounded Staleness** | Reads lag by at most *K* versions or *T* seconds | Good balance — bounded lag with better performance |
| **Session** | Read-your-own-writes within the same session | Default. Other sessions may briefly see older data |
| **Consistent Prefix** | Reads never see out-of-order writes | Guarantees ordering; may be slightly stale |
| **Eventual** | No ordering or freshness guarantees; converges eventually | Lowest latency, highest throughput |

## How It Works

### Step-by-Step Execution

1. **Read account consistency** — The demo calls `client.get_database_account()` to read the account-level consistency policy and displays it.

2. **Reference table** — All five levels are printed with descriptions. The current level is marked with `◄ current`.

3. **Write-then-immediate-read test** — The demo writes a document to one region and immediately reads it from the **furthest** region (no artificial delay). Over 5 rounds, it reports whether the read returned the just-written data.

## Implementation Details

### Reading Account Consistency

```python
account_props = client.get_database_account()
current_level = account_props.ConsistencyPolicy.get(
    "defaultConsistencyLevel", "Unknown"
)
```

### Freshness Test

```python
for i in range(5):
    doc = { "id": new_id(), "regionId": "ConsistencyTest", ... }

    # Write to primary region
    _, write_ms = timed_call(writer_container.upsert_item, doc)

    # Immediate read from remote region (no delay!)
    try:
        _, read_ms = timed_call(
            reader_container.read_item,
            item=doc_id,
            partition_key="ConsistencyTest",
        )
        found = True
    except Exception:
        found = False
```

### What to Expect by Consistency Level

| Level | Expected Result |
|-------|----------------|
| **Strong** | All 5 rounds should show `✔ yes` — reads always return the latest write |
| **Session** | Most rounds show `✔ yes` when using the same session token; cross-session may show `✘ not yet` |
| **Eventual** | Some rounds may show `✘ not yet` — this is expected and correct |

> **Note:** Changing the account-level consistency requires the Azure portal or CLI. This demo observes the current setting — it does not modify it.

## Sample Output

```
══════════════════════════════════════════════════════════════
  Demo 5: Consistency Levels
══════════════════════════════════════════════════════════════

── Step 1 – Account default consistency level ──

  ✔ Account default consistency: Session

── Step 2 – Consistency level reference ──

╒════════════════════╤═══════════════════════════════════════════════╕
│ Level              │ Behaviour                                     │
╞════════════════════╪═══════════════════════════════════════════════╡
│ Strong             │ All regions return the latest committed write │
│ BoundedStaleness   │ Reads may lag by at most K versions or T sec │
│ Session  ◄ current │ Read-your-own-writes within the same session │
│ ConsistentPrefix   │ Reads never see out-of-order writes          │
│ Eventual           │ Fastest reads, no freshness guarantees       │
╘════════════════════╧═══════════════════════════════════════════════╛

── Step 3 – Write-then-immediate-read freshness test ──

╒═════════╤══════════════╤═════════════╤════════════════════════╕
│   Round │   Write (ms) │   Read (ms) │ Immediately Visible?   │
╞═════════╪══════════════╪═════════════╪════════════════════════╡
│       1 │        169.8 │      1300.3 │ ✔ yes                  │
│       2 │         53.4 │       258.7 │ ✔ yes                  │
│       3 │         50.6 │       145.3 │ ✔ yes                  │
│       4 │         56.0 │       153.2 │ ✔ yes                  │
│       5 │         54.6 │       108.2 │ ✔ yes                  │
╘═════════╧══════════════╧═════════════╧════════════════════════╛
```

## Key Takeaway

> **"Tunable consistency — you decide the trade-off."** Cosmos DB is the only globally distributed database that offers five well-defined consistency levels. Choose Strong for financial transactions, Session for most web apps, or Eventual for maximum throughput.

## Related Cosmos DB Concepts

- [Consistency levels in Azure Cosmos DB](https://learn.microsoft.com/azure/cosmos-db/consistency-levels)
- [Consistency level trade-offs](https://learn.microsoft.com/azure/cosmos-db/consistency-levels#consistency-levels-and-throughput)
- [Session tokens](https://learn.microsoft.com/azure/cosmos-db/how-to-manage-consistency#utilize-session-tokens)
