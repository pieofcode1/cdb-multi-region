# Azure DocumentDB Demo 2: Regional Read Routing and Latency

## Scenario

A globally distributed application reads from the nearest Azure DocumentDB cluster while writes remain directed to the active primary through the global endpoint.

The demo compares point-read latency through the primary and replica self endpoints.

## Run

```bash
uv run python run_all_demos.py documentdb 2
```

## Implementation

The demo writes one probe through the global endpoint and waits for it to appear on the replica.

It then performs five `find_one` operations against each cluster's self endpoint and prints average, minimum, and maximum client-observed latency.

Direct endpoints are intentional for this measurement because they prove which regional cluster served each read.

## Customer Talking Points

- Read locality can reduce network latency for users near the replica region.
- The replica is read-only until it is promoted.
- A replica read can lag the active primary because replication is asynchronous.
- Applications must decide whether lower latency or the freshest possible read matters more for each workload.
- Production benchmarking should run from clients located in each target region.

## Expected Result

Both endpoints return the same probe after convergence.

Latency values depend on the demo machine's location and network path, so they should be presented as measurements rather than service guarantees.
