# Azure DocumentDB Demo 4: Active-Passive Failover

## Scenario

A regional outage or planned recovery exercise requires the read-only Azure DocumentDB replica to become the writable cluster.

This demo performs a real promotion, reconnects through the stable global endpoint, writes a new probe, and verifies that the former primary rejects writes.

## Safety Gate

Promotion changes live cluster roles and is intentionally excluded from `documentdb all`.

Run it only against disposable demo resources after verifying the Azure tenant, subscription, resource group, replication health, and application impact.

```bash
uv run python run_all_demos.py documentdb 4
```

The command requires typing `PROMOTE` before any control-plane change occurs.

The standalone provisioner exposes the same explicit operation:

```bash
uv run python provision.py promote-documentdb
```

## Implementation

The demo verifies that `az account show` returns `AZURE_TENANT_ID` for `AZURE_SUBSCRIPTION_ID`.

It invokes `az documentdb mongocluster replica promote` for the configured replica, clears cached PyMongo clients, and reconnects through the global endpoint.

A successful post-promotion insert proves that the global endpoint follows the new write role.

## Promotion Mechanisms

| Mechanism | Typical use | Data-loss posture | Operational note |
|---|---|---|---|
| Graceful promotion | Planned switchover or maintenance | Designed to wait for replica synchronization before role change | Prefer when both clusters are reachable and zero data loss is required |
| Forced promotion | Primary outage or disaster drill | Can lose writes not yet copied by asynchronous replication | Use only when restoring writes is more important than waiting for the primary |
| Service-managed failover | Platform-managed recovery where supported and configured | Depends on service policy and replica state | Validate current Azure DocumentDB regional availability and configuration for the deployed tier |
| Application-managed recovery | Custom orchestration around health checks and promotion APIs | Determined by application checkpoints and selected promotion mode | Useful when business approval, dependency ordering, or custom validation is required |

The current code uses a forced switchover so the customer can see the emergency active-passive path explicitly.

For a planned exercise, change the promotion option to the graceful mode supported by the current Azure CLI/API after validating the command against the installed `documentdb` extension.

## RPO and RTO

Recovery point objective is not guaranteed to be zero for forced promotion because replication is asynchronous.

Recovery time includes outage detection, human or automated decision time, control-plane promotion, DNS and connection refresh, and application retry behavior.

Measure both objectives with representative load and regional network placement before defining production commitments.

## Post-Failover Behavior

- The promoted replica becomes writable.
- The former primary becomes read-only when it is available and the role transition completes.
- Existing clients may need to refresh DNS and pooled connections.
- The demo clears cached clients to force that refresh.
- Applications should retry transient connection failures with bounded backoff.
- Re-establish and validate the desired DR topology after the incident.

## Expected Result

The promotion completes, a write through the global endpoint succeeds, and a direct write to the former primary is rejected.

If the former primary still accepts writes, stop the demonstration and inspect replica roles before proceeding.
