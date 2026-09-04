# Azure DocumentDB Demo 1: Write and Cross-Region Replication

## Scenario

An application writes an order through the Azure DocumentDB global endpoint while a cross-region replica provides disaster-recovery capacity.

The demo polls the replica until the same document appears and reports the observed replication time.

## Architecture

```text
Application -> <primary>.global.mongocluster.cosmos.azure.com
                    |
                    | asynchronous replication
                    v
              Read-only replica
```

## Run

```bash
uv run python run_all_demos.py documentdb 1
```

## Implementation

The demo creates a uniquely identified probe document and inserts it through the global read-write endpoint.

It then connects directly to the replica self endpoint and polls by `_id` for up to 120 seconds.

The reported interval is an observation from this run, not a contractual recovery point objective.

## Customer Talking Points

- The global endpoint remains the application's stable write connection.
- The replica receives changes asynchronously and can serve local reads.
- Replication lag depends on workload, distance, and service conditions.
- An acknowledged primary write can be absent from the replica briefly.
- Forced promotion can therefore lose writes that were not replicated.

## Expected Result

The console shows a successful primary write followed by the time at which the document became visible on the replica.

A timeout means replication did not converge inside the demo window and should be investigated before a failover drill.
