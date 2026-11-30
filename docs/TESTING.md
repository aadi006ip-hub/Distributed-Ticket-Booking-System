# Verification plan

## Executed during authoring

- Python compileall for all application, test and script files: passed.
- Five pure domain unittest methods: passed (seat canonicalization, payment confirmation, late refund, repeated payment, failed payment).

Docker, PostgreSQL, Redis and Kafka were not available in the authoring environment. The full integration suite is provided but not executed. No measured throughput, concurrency or latency results exist.

## Run locally

1. `docker compose up --build -d`
2. `python scripts/smoke_test.py` (fresh data)
3. `docker compose logs outbox notification expiry payment booking`

## Further tests to perform

| Scenario | Expected behavior |
|---|---|
| Concurrent reservation of A1 | One success, one conflict |
| Multi-seat reservation with one unavailable | No partial reservation |
| Same reservation key, changed payload | Conflict |
| Retry same payment | One payment record |
| Failed payment | Booking cancelled and owned seats released |
| Hold expiry | Booking expired, seats reusable |
| Late payment success | Refund; never overwrite another seat owner |
| Redis outage | SQL continues enforcing consistency |
| Kafka outage | Outbox persists; notification arrives after recovery |
| Duplicate Kafka event | One notification row |
| Unauthorized booking read | 404 |

For manual expiry testing set HOLD_SECONDS=10 in .env, recreate containers, reserve a seat and wait beyond expiry. For failure testing stop Redis or Kafka with Compose, reserve using fresh seats, restart and inspect logs/DB. Avoid destructive commands on real data.

For benchmarking, use a tool such as Locust or k6 against a larger dataset and separate browsing and booking traffic. Record workload, hardware, duration, successful bookings/s, conflict rate, P95/P99 and DB lock waits. High contention intentionally returns 409 and must not be counted as successful booking throughput.
