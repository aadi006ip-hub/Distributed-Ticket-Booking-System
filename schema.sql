CREATE TABLE users (
 id uuid PRIMARY KEY, email text UNIQUE NOT NULL, password_hash text NOT NULL
);
CREATE TABLE events (id bigint PRIMARY KEY, name text NOT NULL, venue text NOT NULL);
CREATE TABLE shows (id bigint PRIMARY KEY, event_id bigint NOT NULL REFERENCES events(id), starts_at timestamptz NOT NULL);
CREATE TABLE bookings (
 id uuid PRIMARY KEY, user_id uuid NOT NULL REFERENCES users(id), show_id bigint NOT NULL REFERENCES shows(id),
 status text NOT NULL CHECK(status IN ('PENDING_PAYMENT','CONFIRMED','EXPIRED','CANCELLED')),
 amount_cents bigint NOT NULL DEFAULT 0, expires_at timestamptz NOT NULL,
 request_key text NOT NULL, request_hash text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(user_id, request_key)
);
CREATE TABLE show_seats (
 show_id bigint REFERENCES shows(id), seat_id text, price_cents integer NOT NULL CHECK(price_cents > 0),
 status text NOT NULL DEFAULT 'AVAILABLE' CHECK(status IN ('AVAILABLE','LOCKED','BOOKED')),
 booking_id uuid REFERENCES bookings(id), hold_until timestamptz,
 PRIMARY KEY(show_id, seat_id),
 CHECK((status='AVAILABLE' AND booking_id IS NULL AND hold_until IS NULL) OR
       (status='LOCKED' AND booking_id IS NOT NULL AND hold_until IS NOT NULL) OR
       (status='BOOKED' AND booking_id IS NOT NULL AND hold_until IS NULL))
);
CREATE TABLE booking_items (
 booking_id uuid REFERENCES bookings(id), show_id bigint NOT NULL, seat_id text NOT NULL, price_cents integer NOT NULL,
 PRIMARY KEY(booking_id, seat_id), FOREIGN KEY(show_id,seat_id) REFERENCES show_seats(show_id,seat_id)
);
CREATE TABLE payments (
 id uuid PRIMARY KEY, booking_id uuid NOT NULL UNIQUE, amount_cents bigint NOT NULL,
 status text NOT NULL CHECK(status IN ('SUCCEEDED','FAILED','REFUNDED')),
 idempotency_key text NOT NULL UNIQUE, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE outbox_events (
 id uuid PRIMARY KEY, event_type text NOT NULL, booking_id uuid NOT NULL,
 payload jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now(), published_at timestamptz
);
CREATE TABLE notifications (
 event_id uuid PRIMARY KEY, booking_id uuid NOT NULL, message text NOT NULL, created_at timestamptz DEFAULT now()
);
CREATE INDEX booking_expiry ON bookings(expires_at) WHERE status='PENDING_PAYMENT';
CREATE INDEX outbox_pending ON outbox_events(created_at) WHERE published_at IS NULL;
CREATE INDEX seats_booking ON show_seats(booking_id);
INSERT INTO events VALUES (1,'Demo Movie','Demo Cinema');
INSERT INTO shows VALUES (1,1,now()+interval '30 days');
INSERT INTO show_seats(show_id,seat_id,price_cents)
 SELECT 1, row_name || seat_no, 30000 FROM unnest(ARRAY['A','B','C','D']) row_name CROSS JOIN generate_series(1,20) seat_no;
