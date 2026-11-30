# Distributed Ticket Booking System

A portfolio backend inspired by BookMyShow. FastAPI services demonstrate transactional seat reservations, Redis coordination, idempotent simulated payments, Kafka outbox delivery, and background reconciliation.

**Status:** reference implementation for local development. No real money is charged and no email/SMS is sent. Domain tests pass; Docker integration tests are supplied but have not been executed in the authoring environment. No throughput or availability claims have been measured.

## Architecture

```mermaid
flowchart TD
  C[API client] --> G[NGINX gateway]
  G --> A[Auth service]
  G --> Q[Catalog / seat query service]
  G --> B[Booking / inventory command service]
  A --> P[(PostgreSQL)]
  Q --> P
  Q --> R[(Redis cache)]
  B --> P
  B --> R
  B --> M[Internal simulated payment service]
  M --> P
  P --> O[Outbox publisher]
  O --> K[Kafka]
  K --> N[Notification worker]
  N --> P
  E[Expiry / reconciliation worker] --> P
  E --> M
```

## Quick start

Prerequisites: Docker Desktop (or Docker Engine with Compose v2), and Python 3 for the smoke test. From the repository directory:

```bash
cp .env.example .env
# Windows PowerShell: Copy-Item .env.example .env
# Replace local demo secrets if exposing outside your own machine.
docker compose up --build -d
docker compose ps
docker compose logs -f booking payment outbox notification
```

Gateway: `http://localhost:8080`. All other services are accessible only on the Compose network. A demo movie, one future show (ID 1) and 80 seats A1–D20 are seeded automatically. Amounts are integer minor units, with no actual currency transfer.

### Run the end-to-end demo

```bash
python scripts/smoke_test.py
```

The script registers two users, races them for A1, confirms the winner, retries payment, checks ownership and multi-seat rollback, simulates a failed payment, and waits for a Kafka notification. Run against a fresh database. To reset **all local data**, use `docker compose down -v` then `docker compose up --build -d`. Do not use the volume deletion command if you need to preserve data.

### Manual API walkthrough (Bash)

```bash
curl -s -X POST http://localhost:8080/auth/register \
 -H 'Content-Type: application/json' \
 -d '{"email":"demo@example.com","password":"DemoPass123!"}'
# Copy the returned access_token:
TOKEN='paste-token-here'
curl -s http://localhost:8080/events
curl -s http://localhost:8080/events/1/shows
curl -s http://localhost:8080/shows/1/seats
curl -s -X POST http://localhost:8080/bookings \
 -H "Authorization: Bearer $TOKEN" -H 'Idempotency-Key: demo-reservation-1' \
 -H 'Content-Type: application/json' -d '{"show_id":1,"seat_ids":["B1","B2"]}'
# Copy the returned id:
BOOKING='paste-booking-id-here'
curl -s -X POST "http://localhost:8080/bookings/$BOOKING/pay" \
 -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{}'
curl -s "http://localhost:8080/bookings/$BOOKING/confirmation" -H "Authorization: Bearer $TOKEN"
```

Repeat the same payment request to see idempotency. To simulate a decline, use `{"simulate_failure":true}` on the first payment attempt of a different booking. A failed payment cancels the reservation; this demo intentionally allows only one logical payment per booking. Seat holds expire after 300 seconds by default; change `HOLD_SECONDS` in `.env` and recreate containers to test faster.

## API summary

| Method | Path | Auth | Notes |
|---|---|---|---|
| POST | /auth/register | No | email, password; returns JWT |
| POST | /auth/login | No | email, password |
| GET | /events | No | seeded catalog |
| GET | /events/{id}/shows | No | show timings |
| GET | /shows/{id}/seats | No | cached seat snapshot; poll for near-real-time updates |
| POST | /bookings | JWT | show_id, seat_ids, Idempotency-Key header |
| GET | /bookings/{id} | JWT | owner only |
| POST | /bookings/{id}/pay | JWT | simulate_failure optional; booking ID is stable payment key |
| POST | /bookings/{id}/cancel | JWT | pending reservation only |
| GET | /bookings/{id}/confirmation | JWT | booking and recorded async notification |

## Source tree

```text
app/
  common.py                 # config, JWT verification, DB, outbox helper
  domain.py                 # pure state decisions
  locks.py                  # Redis owner-token lease
  booking_logic.py          # transactional reservation and reconciliation
  payment_client.py         # internal HTTP client
  services/
    auth.py                 # register/login
    catalog.py              # event and seat reads
    booking.py              # reservation/payment REST API
    payment.py              # simulated provider with durable ledger
  expiry.py                 # background expiry/refund reconciliation
  outbox.py                 # database-to-Kafka publisher
  notification.py           # idempotent Kafka consumer
schema.sql                  # PostgreSQL DDL and demo data
compose.yaml                # local infrastructure and services
nginx.conf                  # gateway and basic throttling
Dockerfile
requirements.txt
scripts/smoke_test.py       # end-to-end integration checks
tests/test_domain.py        # standalone unit tests
docs/HLD.md
docs/LLD.md
docs/TESTING.md
```

## Unit tests

No third-party packages are needed for these pure domain tests:

```bash
python -m unittest discover -s tests -v
python -m compileall -q app scripts tests
```

## Design decisions

- PostgreSQL is the source of truth. Conditional updates and one transaction prevent two active owners of one show seat and guarantee all-or-nothing multi-seat reservation.
- Redis short owner-token leases reduce concurrent contention. The durable five-minute hold is in PostgreSQL; correctness does not depend on Redis remaining available.
- Seat availability uses a two-second cache and best-effort invalidation; final reservations always revalidate in SQL. Clients poll rather than use WebSockets.
- Payment ledger persists a single result per booking. Reconciliation checks the current reservation and refunds simulated late charges.
- Booking transitions and outbox inserts commit together. Kafka may redeliver; notification rows deduplicate on event ID.
- The local demo uses one PostgreSQL database for convenience, including cross-table reconciliation. Catalog and inventory command are split by responsibility; independent service databases, MongoDB, provider webhooks, real notifications, UI, connection pooling, TLS, distributed tracing, Kubernetes and multi-region infrastructure are future improvements.

## GitHub

Create an empty repository named `distributed-ticket-booking-system`, then:

```bash
git init
git add .
git commit -m "Implement ticket booking reference project"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/distributed-ticket-booking-system.git
git push -u origin main
```

Do not commit `.env` or secrets. Review the code, run the tests and make your own improvements before listing it as your work.

## Learning reference

Rahul Rajat Singh, *Mastering System Design: From Basics to Cracking Interviews*, Section 13, “Design a Ticketing System (BookMyShow).” This project adapts the architectural ideas; the implementation and documentation are separate from the course slides.
