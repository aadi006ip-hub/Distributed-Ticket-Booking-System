# Low-Level Design

## Domain model

```mermaid
erDiagram
 USERS ||--o{ BOOKINGS : creates
 EVENTS ||--o{ SHOWS : schedules
 SHOWS ||--o{ SHOW_SEATS : contains
 SHOWS ||--o{ BOOKINGS : receives
 BOOKINGS ||--o{ BOOKING_ITEMS : includes
 SHOW_SEATS ||--o{ BOOKING_ITEMS : history
 BOOKINGS ||--o| PAYMENTS : charges
 BOOKINGS ||--o{ OUTBOX_EVENTS : emits
 BOOKINGS ||--o{ NOTIFICATIONS : receives
```

The show_seats primary key is (show_id, seat_id). A booking item represents historical allocation, while show_seats.booking_id represents current ownership. One booking may contain up to eight distinct seats. Payment uniqueness on booking_id and idempotency_key prevents multiple simulated charges. The notification primary key is event_id.

## Python modules and classes

```mermaid
classDiagram
 class Reservation {
   +int show_id
   +list seat_ids
 }
 class PaymentRequest {
   +bool simulate_failure
 }
 class Charge {
   +UUID booking_id
   +int amount_cents
   +str idempotency_key
   +bool simulate_failure
 }
 class BookingLogic {
   <<module>>
   +reserve(uid, show_id, seats, key)
   +reconcile(bid, payment_status, cancel)
   +release(conn, booking, status)
 }
 class PaymentClient {
   <<module>>
   +charge(booking, simulate_failure)
   +lookup(bid)
   +refund(bid)
 }
 class SeatLocks {
   <<module>>
   +seat_locks(show_id, seat_ids)
 }
 Reservation --> BookingLogic
 PaymentRequest --> PaymentClient
 PaymentClient --> Charge
 BookingLogic --> SeatLocks
```

This implementation intentionally uses functional service modules, Pydantic request classes and SQL rather than claiming an object-oriented repository abstraction that is not present in the code.

## Reservation sequence

```mermaid
sequenceDiagram
 participant U as User
 participant B as Booking API
 participant R as Redis
 participant D as PostgreSQL
 participant P as Payment service
 participant O as Outbox
 participant K as Kafka
 participant N as Notification worker
 U->>B: POST /bookings with idempotency key
 B->>R: SET NX EX (owner token)
 B->>D: Begin; create booking; conditional seat updates
 alt any seat unavailable
 D-->>B: zero rows updated
 B->>D: rollback
 B-->>U: 409 Conflict
 else all seats available
 B->>D: Insert booking items and outbox; commit
 B->>R: Compare-and-delete lease; invalidate cache
 B-->>U: PENDING_PAYMENT, expiry
 U->>B: POST /bookings/id/pay
 B->>P: Stable booking payment key
 P->>D: Persist unique payment result
 P-->>B: payment outcome
 B->>D: Lock booking and owned seats; validate expiry
 alt successful and valid
 B->>D: Confirm booking, mark seats booked, insert outbox; commit
 B-->>U: CONFIRMED
 O->>D: Claim outbox event
 O->>K: Publish event
 K->>N: Deliver event
 N->>D: Insert notification once
 else payment declined or hold expired
 B->>D: Release only seats still owned by booking
 opt late successful payment
 B->>P: Idempotent simulated refund
 end
 B-->>U: CANCELLED or EXPIRED
 end
 end
```

## State transitions

```mermaid
stateDiagram-v2
 [*] --> PENDING_PAYMENT
 PENDING_PAYMENT --> CONFIRMED: valid hold and payment success
 PENDING_PAYMENT --> CANCELLED: decline or user cancel
 PENDING_PAYMENT --> EXPIRED: timeout / lost ownership
 CONFIRMED --> [*]
 CANCELLED --> [*]
 EXPIRED --> [*]
```

Seat states: AVAILABLE -> LOCKED -> BOOKED; LOCKED -> AVAILABLE on expiry/cancellation. Expired seats can be reclaimed atomically by another reservation; the old booking's cleanup filters by its own booking ID. Confirmed bookings are not cancellable in this version.

## Concurrency invariants

1. Sort seat IDs before acquiring Redis leases and SQL rows. Use a single SQL transaction for all requested seats; a conflict raises HTTP 409 and rolls back everything.
2. Reserve uses an atomic conditional UPDATE, accepting only available or expired locked rows. Booking request key is unique per user, with a fingerprint to reject different payloads.
3. Redis leases use random owner tokens and Lua compare-and-delete; never delete someone else's lock. A lease is a contention optimization, not authority.
4. Reconciliation locks the booking row, then the owned seats, checks the current database clock and item count. Only valid holds can become BOOKED. No database lock is held during payment HTTP calls.
5. A late successful payment cannot confirm an expired reservation. A repeatable simulated refund compensates. The worker retries if an HTTP failure interrupts compensation.
6. All booking state events are inserted in the same DB transaction as state changes. Consumer deduplication handles redelivery. No end-to-end exactly-once claim.

## API and error semantics

See README API table. 401 invalid/missing auth, 404 missing resource or not owned, 409 unavailable seat or incompatible state/key, 422 invalid payload, 503 uncertain payment outcome. HTTP 201 on reservation creation/replay is intentional. Amounts are derived from database seat prices, not supplied by user. Payment result cannot be forged via public request fields; simulated_failure is only a demo control. Production requires TLS, real provider signature checks, rate limits keyed by authenticated principal, secure secrets, and validation appropriate to payment regulations.
