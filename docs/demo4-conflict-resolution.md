# Demo 4: Conflict Resolution — Last Writer Wins (LWW)

## Scenario

When multiple regions can accept writes simultaneously, the same document can be updated concurrently from different locations. This creates a **write conflict**. Azure Cosmos DB resolves these conflicts automatically using a configurable policy — the default is **Last Writer Wins (LWW)** based on the `_ts` (timestamp) field.

This demo proves that:

- Concurrent writes to the **same document** from different regions are accepted.
- Cosmos DB automatically resolves the conflict — no application-level merge logic needed.
- After resolution, **all regions converge** to the same final state.

## How It Works

### Architecture

```
  Thread A (Central US)             Thread B (West US)
  ┌───────────────────┐             ┌───────────────────┐
  │ product = Alpha   │             │ product = Beta    │
  │ price   = 25.00   │             │ price   = 42.00   │
  └────────┬──────────┘             └────────┬──────────┘
           │ upsert                          │ upsert
           ▼                                 ▼
     ┌───────────┐                     ┌───────────┐
     │ Central US│◄───── conflict ────►│  West US  │
     │  Replica  │     resolution      │  Replica  │
     └───────────┘                     └───────────┘
                    ┌─────────────┐
                    │ Final state │
                    │ _ts = higher│
                    │ → Beta wins │
                    └─────────────┘
```

### Step-by-Step Execution

1. **Create a base document** — A shared document (`Widget-Original`, price $10) is inserted via the primary region. A 3-second pause allows full replication.

2. **Concurrent updates** — Two Python threads simultaneously upsert changes to the same document:
   - **Thread A** (Central US): sets `product=Widget-Alpha`, `price=25.00`
   - **Thread B** (West US): sets `product=Widget-Beta`, `price=42.00`

3. **Read resolved state** — After a 4-second pause for conflict resolution and replication, the demo reads the document from every region to confirm convergence.

## Implementation Details

### Concurrent Upserts via Threads

```python
def update_from_region(region_name, product, price):
    client = get_client(preferred_regions=[region_name])
    container = get_container(client)
    update = {
        "id": doc_id,
        "regionId": "ConflictDemo",
        "product": product,
        "price": price,
        "lastUpdatedBy": region_name,
        "updatedAt": utcnow_iso(),
    }
    resp = container.upsert_item(update)

t1 = threading.Thread(target=update_from_region, args=(region_a, "Widget-Alpha", 25.00))
t2 = threading.Thread(target=update_from_region, args=(region_b, "Widget-Beta", 42.00))
t1.start()
t2.start()
t1.join()
t2.join()
```

### How LWW Resolution Works

| Property | Value |
|----------|-------|
| **Conflict resolution policy** | Last Writer Wins (default) |
| **Conflict resolution path** | `/_ts` (system-generated timestamp) |
| **Winner** | The write with the higher `_ts` value |
| **Loser** | Silently discarded (or stored in the conflict feed if configured) |

The `_ts` field is a Unix epoch timestamp set by Cosmos DB at write time. Because Thread B's write arrives slightly later, its `_ts` is higher and it wins.

### Verification

```python
for region in config.REGIONS:
    client = get_client(preferred_regions=[region])
    container = get_container(client)
    item = container.read_item(item=doc_id, partition_key="ConflictDemo")
    # → Both regions return product="Widget-Beta", price=42.00
```

## Sample Output

```
══════════════════════════════════════════════════════════════
  Demo 4: Conflict Resolution – Last Writer Wins (LWW)
══════════════════════════════════════════════════════════════

── Step 2 – Concurrent updates from two regions ──

╒════════════╤══════════════╤═════════╤════════════╕
│ Region     │ Product      │   Price │        _ts │
╞════════════╪══════════════╪═════════╪════════════╡
│ Central US │ Widget-Alpha │      25 │ 1773671866 │
│ West US    │ Widget-Beta  │      42 │ 1773671873 │
╘════════════╧══════════════╧═════════╧════════════╛

── Step 3 – Read final (resolved) state from each region ──

╒═══════════════╤═════════════╤═════════╤═══════════════════╕
│ Read Region   │ Product     │   Price │ Last Updated By   │
╞═══════════════╪═════════════╪═════════╪═══════════════════╡
│ Central US    │ Widget-Beta │      42 │ West US           │
│ West US       │ Widget-Beta │      42 │ West US           │
╘═══════════════╧═════════════╧═════════╧═══════════════════╛

  ✔ Conflict resolved via Last-Writer-Wins — all regions see the same final state!
```

## Key Takeaway

> **"No merge code needed."** Cosmos DB's built-in LWW policy automatically resolves concurrent write conflicts. The document with the highest `_ts` wins, and all regions converge to the same state — zero application-level conflict handling required.

## All Conflict Resolution Mechanisms in Azure Cosmos DB

Azure Cosmos DB provides three conflict resolution mechanisms. The policy is set **per container** at creation time and cannot be changed after the container is created.

### 1. Last Writer Wins (LWW) — *Default, used in this demo*

| Aspect | Detail |
|--------|--------|
| **How it works** | Cosmos DB compares a numeric property on each conflicting write. The write with the **highest value** wins; the loser is discarded (or sent to the conflict feed). |
| **Default path** | `/_ts` — the system-generated Unix timestamp set at write time. |
| **Custom path** | You can specify any numeric property (e.g., `/version`, `/priority`). If the property is missing on a document, that document always loses. |
| **When to use** | Simple scenarios where "latest update wins" is acceptable — user profiles, shopping carts, status updates. |
| **Limitations** | No merge logic — the entire losing document is discarded. Not suitable when you need to combine changes from both writes. |

```json
// Container creation with custom LWW path
{
  "conflictResolutionPolicy": {
    "mode": "LastWriterWins",
    "conflictResolutionPath": "/priority"
  }
}
```

### 2. Custom Stored Procedure

| Aspect | Detail |
|--------|--------|
| **How it works** | You register a **server-side stored procedure** on the container. When a conflict is detected, Cosmos DB invokes the stored procedure with both the winning and losing documents, and the procedure decides the final state. |
| **Merge logic** | The stored procedure can merge fields, sum values, concatenate arrays, or apply any custom logic — it has full control. |
| **When to use** | When you need field-level merges (e.g., merging shopping cart items from two regions) or domain-specific resolution rules. |
| **Limitations** | The stored procedure must complete within the execution time limit. If it fails or is not registered, conflicts fall back to the conflict feed. |

```json
// Container creation with stored procedure resolution
{
  "conflictResolutionPolicy": {
    "mode": "Custom",
    "conflictResolutionProcedure": "dbs/mydb/colls/mycontainer/sprocs/resolveConflict"
  }
}
```

**Example stored procedure (conceptual):**

```javascript
function resolveConflict(incomingRecord, existingRecord, isTombstone, conflictingRecords) {
    // Merge logic: keep the higher quantity from either write
    if (incomingRecord.quantity > existingRecord.quantity) {
        existingRecord.quantity = incomingRecord.quantity;
    }
    // Keep the latest timestamp
    if (incomingRecord._ts > existingRecord._ts) {
        existingRecord.lastUpdatedBy = incomingRecord.lastUpdatedBy;
    }
    // Write the merged result
    var accepted = collection.replaceDocument(existingRecord._self, existingRecord);
    if (!accepted) throw "replaceDocument failed";
}
```

### 3. Custom (Async) — Conflict Feed

| Aspect | Detail |
|--------|--------|
| **How it works** | Conflicts are **not resolved automatically**. Instead, both writes are accepted, and the losing write is written to a read-only **conflict feed**. Your application reads the feed and resolves conflicts asynchronously. |
| **When to use** | When resolution requires human review, external system calls, or complex business rules that cannot run in a stored procedure. |
| **Conflict feed** | A special system container per collection. Conflicts expire after the configurable TTL (default: based on container TTL settings). |
| **Limitations** | Requires application-level polling. If conflicts are not consumed, they accumulate and eventually expire. |

```json
// Container creation with conflict feed (no auto resolution)
{
  "conflictResolutionPolicy": {
    "mode": "Custom"
    // No conflictResolutionProcedure — conflicts go to the feed
  }
}
```

**Reading the conflict feed (Python SDK):**

```python
conflicts = container.list_conflicts()
for conflict in conflicts:
    print(conflict)
    # Apply your resolution logic, then delete the conflict
    container.delete_conflict(conflict)
```

### Comparison Summary

| Mechanism | Resolution Timing | Merge Support | Complexity | Best For |
|-----------|------------------|---------------|------------|----------|
| **LWW (default)** | Immediate, automatic | No — whole doc wins/loses | Lowest | Most CRUD apps |
| **Custom Stored Procedure** | Immediate, automatic | Yes — field-level merge | Medium | Domain-specific merge logic |
| **Conflict Feed (Async)** | Deferred, app-driven | Yes — full flexibility | Highest | Human review, external systems |

> **Important:** The conflict resolution policy is set at **container creation time** and cannot be changed afterwards. Plan your policy before creating production containers.

## Related Cosmos DB Concepts

- [Conflict resolution policies](https://learn.microsoft.com/azure/cosmos-db/conflict-resolution-policies)
- [Manage conflict resolution policies](https://learn.microsoft.com/azure/cosmos-db/how-to-manage-conflicts)
- [Conflict feed](https://learn.microsoft.com/azure/cosmos-db/how-to-manage-conflicts#read-from-conflict-feed)
- [Multi-region writes](https://learn.microsoft.com/azure/cosmos-db/how-to-multi-master)
