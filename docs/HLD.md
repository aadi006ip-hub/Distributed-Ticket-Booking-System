# High-Level Design

## Scope and requirements

Browse events and shows, inspect seat availability, reserve 1–8 seats, pay through a simulated provider, cancel an unpaid hold, and record confirmation asynchronously. Authentication uses signed JWTs and scrypt password hashes. Seeded events replace admin management in this version. Security, consistency and fast read responses are design goals, not certified production properties.

The original case study assumes five million users, one million daily active users, 100,000 concurrent users, 500,000 daily bookings and 2,000 peak bookings per second. These are hypothetical targets, not claims about this implementation. A single-machine Compose deployment is not designed to demonstrate this capacity.

## Components

See the Mermaid architecture in README.md. NGINX routes HTTP to auth, catalog and booking. Booking calls an internal payment service. PostgreSQL stores authoritative state and transactional outbox events; Redis caches availability and coordinates short reservation attempts. Kafka carries booking events to notification consumers. An expiry worker reconciles database holds and payment outcomes.

## Read and write separation

Catalog reads use cached snapshots (2s TTL); booking commands use PostgreSQL. This is lightweight CQRS-style separation, not a fully independent event-sourced read model. Cache entries can be stale. Correctness is decided only on writes.

## Reliability and scaling

- Scale stateless API instances horizontally, use a connection pool, and size DB connections deliberately; the demo opens per-operation connections.
- Partition by show or venue only after measuring contention. Keep all seats in one booking within one transaction boundary. Hot shows need waiting rooms/admission control and bounded concurrency.
- Redis may fail or expire while an operation runs. SQL conditions remain the final authority.
- Payment HTTP timeouts are ambiguous; never create a new logical payment to retry. Worker reconciliation is durable and repeated.
- Kafka outages delay notifications but do not roll back successful reservations. Outbox rows remain pending until publication. Kafka acknowledgement followed by process crash can cause duplicates; consumers deduplicate.
- Local Compose is a single point of failure; production needs DB backups, replicated brokers, HA Redis, TLS, secrets, monitoring, provider webhooks with verification and dedicated service data ownership.
- Observability targets: request rate, P95/P99 latency, seat conflicts, DB lock waits, Redis hit ratio, outbox age, consumer lag, reconciliation backlog and refund failure rate. No measured values supplied.

## Trade-offs

Use one PostgreSQL instance and shared schema to keep the transaction boundary understandable and demo setup simple. Payment service has its own ledger table; production should replace cross-table reads with a payment event/reconciliation interface. Catalog data is relational instead of MongoDB because flexible search is outside the minimum scope. Redis coordination is a 15-second lease, while durable seat holds are five minutes; this differs intentionally from the course's proposed five-minute Redis-only lock.
