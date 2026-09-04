# Azure Multi-Region Database Demo

A customer-facing Python demo that compares two Azure multi-region database architectures using the same order workload.

| Service | Topology | Write behavior | Failover model |
|---|---|---|---|
| Azure Cosmos DB for NoSQL | Active-active | Writes accepted in every configured region | SDK routing and service-managed regional failover |
| Azure DocumentDB | Active-passive | Global endpoint writes to one primary; replica is read-only | Explicit replica promotion changes the write role |

The scenarios cover writes, regional reads, measured latency, replication verification, and recovery behavior.

---

## Prerequisites

| Requirement | Details |
|---|---|
| **Python** | 3.10+ |
| **uv** | Dependency and command management |
| **Azure CLI** | Authenticated to the intended tenant and subscription |
| **Azure Cosmos DB** | Optional; NoSQL API with multi-region writes enabled |
| **Azure DocumentDB** | Optional; primary plus cross-region replica with `GeoReplicas` enabled |

> Azure DocumentDB clusters and multi-region Cosmos DB accounts are billable resources.
> Run `plan` first, review names, regions, SKUs, firewall scope, and role assignments, then run `apply` only when ready.

### Enable Multi-Region Writes

In the Azure Portal:
1. Navigate to your Cosmos DB account → **Replicate data globally**
2. Add 2+ regions
3. Enable **Multi-region Writes** (toggle ON)

---

## Quick Start

### 1. Clone & install dependencies

```bash
cd cdb-multi-region
uv sync
```

### 2. Configure environment

Copy the example `.env` file and fill in your values:

```bash
cp .env.example .env
```

Edit `.env`:

```ini
COSMOS_ENDPOINT=https://<your-account>.documents.azure.com:443/
COSMOS_DATABASE=MultiRegionDemo
COSMOS_CONTAINER=Orders
COSMOS_REGIONS=East US,West US,West Europe
COSMOS_PARTITION_KEY=/regionId
```

For automated provisioning, also set the Azure control-plane values and globally unique resource names shown in [.env.example](.env.example).

### 3. Preview and provision the services

Every argument can be supplied in `.env` or overridden on the command line.

```bash
# Show commands only; no Azure resources are changed.
uv run python provision.py plan --service all

# Provision both services after reviewing the plan.
uv run python provision.py apply --service all

# Provision one side of the comparison independently.
uv run python provision.py apply --service cosmos
uv run python provision.py apply --service documentdb

# Inspect the configured topology.
uv run python provision.py status --service all
```

The apply operation is repeatable: existing accounts, clusters, databases, containers, and deterministic Cosmos DB role assignments are reused.

DocumentDB provisioning enables public network access for the demo and only creates firewall rules when `DEMO_CLIENT_IP` is set.
Use private connectivity for production environments.

#### Authentication

The project supports two authentication modes controlled by `COSMOS_AUTH_MODE` in `.env`:

| Mode | `.env` setting | Description |
|------|---------------|-------------|
| **AAD (recommended)** | `COSMOS_AUTH_MODE=aad` | Uses `DefaultAzureCredential` from `azure-identity`. No key needed. |
| **Key** | `COSMOS_AUTH_MODE=key` | Uses `COSMOS_KEY` from `.env`. Requires local auth to be enabled on the account. |

> **Note:** If the Cosmos DB account has **Local Authorization disabled** (the default for security-hardened accounts), you **must** use AAD auth. Key-based auth will fail with a `Forbidden` error.

### 4. Assign RBAC Role (required for Cosmos DB AAD auth)

When using AAD authentication, your identity needs the **Cosmos DB Built-in Data Contributor** role on the account. Without this role, all data-plane operations (reads, writes, queries) will fail with `403 Forbidden`.

#### Find your principal ID

```bash
# Get the Object ID of the currently signed-in user
az ad signed-in-user show --query id -o tsv
```

> If you are using a service principal or managed identity, use its Object ID instead.

#### Assign the role

```bash
az cosmosdb sql role assignment create \
  --account-name <your-cosmos-account> \
  --resource-group <your-resource-group> \
  --scope "/" \
  --principal-id <your-principal-id> \
  --role-definition-id "00000000-0000-0000-0000-000000000002"
```

| Parameter | Value |
|-----------|-------|
| `--role-definition-id` | `00000000-0000-0000-0000-000000000002` — **Cosmos DB Built-in Data Contributor** (read + write + query) |
| `--scope` | `"/"` — applies to the entire account (databases & containers) |

> **Cosmos DB Built-in Data Reader** (`00000000-0000-0000-0000-000000000001`) is also available if you only need read access.

#### Verify the assignment

```bash
az cosmosdb sql role assignment list \
  --account-name <your-cosmos-account> \
  --resource-group <your-resource-group> \
  --query "[].{Principal:principalId, Role:roleDefinitionId, Scope:scope}" \
  -o table
```

#### Ensure Azure CLI is authenticated

```bash
# Interactive login (browser)
az login

# Or device-code flow (e.g. remote/headless environments)
az login --use-device-code --tenant <your-tenant-id>
```

`DefaultAzureCredential` will pick up the Azure CLI token automatically. If your MFA session expires, re-run `az login`.

The provisioner performs this assignment when `AZURE_PRINCIPAL_ID` is configured.

### 5. Setup database & seed data

```bash
uv run python setup_database.py
uv run python seed_data.py
```

### 6. Run demos

**Interactive menu:**
```bash
uv run python run_all_demos.py
```

**Run a specific demo:**
```bash
uv run python run_all_demos.py cosmos 1
uv run python run_all_demos.py cosmos all
uv run python run_all_demos.py documentdb 1
uv run python run_all_demos.py documentdb all
```

`documentdb all` intentionally runs only non-destructive scenarios 1-3.
DocumentDB demo 4 performs a real promotion and requires typing `PROMOTE`.

### 7. Cleanup (after demo)

```bash
uv run python cleanup.py
```

---

## Demo Scenarios

### Shared customer narrative

| Capability | Cosmos DB demo | DocumentDB demo |
|---|---|---|
| Write and replicate | Cosmos 1 | DocumentDB 1 |
| Compare regional reads | Cosmos 2 and 3 | DocumentDB 2 |
| Verify distribution | Cosmos 7 | DocumentDB 3 |
| Demonstrate recovery | Cosmos 6 | DocumentDB 4 |

The implementations deliberately preserve each service's real semantics rather than implying that active-active routing and active-passive promotion are equivalent.

### Demo 1: Multi-Region Write
Writes order documents from SDK clients configured with different preferred regions. Then reads each document back from **every** region to prove global replication.

**Key takeaway:** Writes succeed in any region; data is replicated globally and readable everywhere.

> **[Read full documentation →](docs/demo1-multi-region-write.md)**

---

### Demo 2: Regional Read Routing
Inserts a probe document and reads it from each region 5 times. Compares average, min, and max latency per region.

**Key takeaway:** The SDK routes reads to the preferred (nearest) region, delivering lower latency.

> **[Read full documentation →](docs/demo2-regional-read-routing.md)**

---

### Demo 3: Latency Comparison (Read & Write)
Benchmarks both read and write operations across all regions with per-region statistics (avg, min, max, P50).

**Key takeaway:** Multi-region write accounts provide low-latency writes from **every** region, not just the primary.

> **[Read full documentation →](docs/demo3-latency-comparison.md)**

---

### Demo 4: Conflict Resolution (Last Writer Wins)
Concurrently updates the **same document** from two different regions using threads. Reads the resolved state from all regions.

**Key takeaway:** Cosmos DB automatically resolves conflicts using Last-Writer-Wins (`_ts` timestamp). All regions converge to the same final state.

> **[Read full documentation →](docs/demo4-conflict-resolution.md)**

---

### Demo 5: Consistency Levels
Displays the account's current consistency level with an explanation of all 5 levels. Performs a write-then-immediate-read test across regions.

**Key takeaway:** Demonstrates the trade-off between consistency guarantees and latency. Strong = always fresh but slower; Eventual = fastest but may be stale.

> **[Read full documentation →](docs/demo5-consistency-levels.md)**

---

### Demo 6: Failover Simulation
Benchmarks operations under 3 scenarios:
1. **Normal** – all regions available
2. **Failover** – primary region removed from preferred list
3. **Restored** – primary region added back

**Key takeaway:** The scenario demonstrates SDK preferred-region routing behavior without causing a real Azure regional outage.

> **[Read full documentation →](docs/demo6-failover-simulation.md)**

---

### Demo 7: Global Data Distribution & Verification
Bulk-inserts 20 orders, then runs COUNT and SUM aggregate queries from every region to verify identical results.

**Key takeaway:** All regions return the same aggregates, proving complete data replication.

> **[Read full documentation →](docs/demo7-global-distribution.md)**

### Azure DocumentDB active-passive scenarios

1. **[Write and cross-region replication](docs/documentdb-demo1-replication.md)** writes through the stable global endpoint and observes asynchronous convergence on the replica.
2. **[Regional read routing and latency](docs/documentdb-demo2-regional-reads.md)** compares reads against the primary and replica self endpoints.
3. **[Distribution verification](docs/documentdb-demo3-distribution.md)** compares aggregate results after replication.
4. **[Real failover drill](docs/documentdb-demo4-failover.md)** promotes the replica and verifies post-promotion writes and former-primary behavior.

---

## Project Structure

```
cdb-multi-region/
├── .env.example              # Environment variable template
├── .gitignore
├── pyproject.toml            # uv project & dependencies
├── helpers.py                # Pretty-print utilities & timing helpers
├── setup_database.py         # One-time DB/container creation
├── seed_data.py              # Populate with 50 sample orders
├── cleanup.py                # Delete the demo database
├── run_all_demos.py          # Interactive menu / CLI runner
├── docs/
│   ├── demo1-multi-region-write.md
│   ├── demo2-regional-read-routing.md
│   ├── demo3-latency-comparison.md
│   ├── demo4-conflict-resolution.md
│   ├── demo5-consistency-levels.md
│   ├── demo6-failover-simulation.md
│   └── demo7-global-distribution.md
└── demos/
    ├── __init__.py
  ├── cosmosdb/
  │   ├── config.py
  │   ├── client_factory.py
  │   ├── demo1_multi_region_write.py
  │   ├── demo2_regional_read_routing.py
  │   ├── demo3_latency_comparison.py
  │   ├── demo4_conflict_resolution.py
  │   ├── demo5_consistency_levels.py
  │   ├── demo6_failover_simulation.py
  │   └── demo7_global_distribution.py
  └── documentdb/
    ├── config.py
    ├── client_factory.py
    └── dr.py
```

## Best Practices Demonstrated

| Practice | Where |
|---|---|
| **Singleton CosmosClient** | `demos/cosmosdb/client_factory.py` – cached per preferred-region list |
| **Preferred regions config** | Every demo creates clients with explicit `preferred_locations` |
| **Async-ready patterns** | `timed_call()` helper for latency measurement |
| **Retry-friendly design** | SDK handles 429 throttling with built-in retry |
| **Diagnostics logging** | `enable_diagnostics_logging=True` on client creation |
| **High-cardinality partition key** | `/regionId` distributes data evenly |
| **Idempotent setup** | `create_database_if_not_exists` / `create_container_if_not_exists` |

---

## Talking Points for Customer Demo

1. **"Write anywhere, read everywhere"** – Demo 1 & 7 show data written in one region is instantly available globally.
2. **"Automatic conflict resolution"** – Demo 4 proves no app-level merge logic needed for LWW.
3. **"Single-digit millisecond latency"** – Demo 3 shows real latency numbers per region.
4. **"Recovery paths match the architecture"** – Cosmos clients can reroute across writable regions, while DocumentDB changes write roles through promotion.
5. **"Tunable consistency"** – Demo 5 explains the 5 consistency levels and their trade-offs.
6. **"Availability is configuration-dependent"** – Confirm the current Azure SLA for the selected service, regions, consistency level, and operation type before quoting a commitment.

---

## License

MIT
