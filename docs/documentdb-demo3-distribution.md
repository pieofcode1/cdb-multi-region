# Azure DocumentDB Demo 3: Distribution Verification

## Scenario

A team wants evidence that its disaster-recovery replica contains the same logical order data as the active primary.

The demo writes a batch and compares aggregate query results across both regions.

## Run

```bash
uv run python run_all_demos.py documentdb 3
```

## Implementation

The demo inserts 20 uniquely identified probe documents through the global endpoint.

It waits until the final inserted document is visible on the replica, then runs the same filtered aggregation against the primary and replica.

The aggregation returns document count and total order amount.

The scenario fails when the two result tuples differ.

## Customer Talking Points

- Matching aggregates provide an easy visual replication check for a customer demo.
- Seeing the last inserted identifier is a practical convergence signal for this ordered batch, but it is not a formal consistency proof.
- Production DR validation should also monitor replica health and replication lag.
- Validation queries should use business invariants such as counts, totals, and checkpoints.
- The demo leaves records in place so results can be inspected after execution.

## Expected Result

The primary and replica rows show identical counts and totals after replication catches up.

A mismatch raises an error instead of presenting partial convergence as success.
