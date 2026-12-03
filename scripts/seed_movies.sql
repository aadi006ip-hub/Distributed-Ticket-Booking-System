
BEGIN;

-- Add demo movies

INSERT INTO events (id, name, venue)
VALUES
    (2, 'Interstellar', 'PVR Cinema'),
    (3, 'Inception', 'INOX Cinema'),
    (4, '3 Idiots', 'Cinepolis'),
    (5, 'Oppenheimer', 'PVR IMAX'),
    (6, 'Jawan', 'INOX Cinema'),
    (7, 'Dune: Part Two', 'PVR IMAX')
ON CONFLICT (id) DO NOTHING;


-- Add three shows for each movie

INSERT INTO shows (id, event_id, starts_at)
SELECT
    e.id * 10 + t.show_no,
    e.id,
    (
        (now() AT TIME ZONE 'Asia/Kolkata')::date
        + 1
        + t.show_time
    ) AT TIME ZONE 'Asia/Kolkata'

FROM events e

CROSS JOIN (
    VALUES
        (1, TIME '10:00'),
        (2, TIME '14:30'),
        (3, TIME '19:00')
) AS t(show_no, show_time)

WHERE e.id BETWEEN 2 AND 7

ON CONFLICT (id) DO NOTHING;


-- Create seats for each show

INSERT INTO show_seats (
    show_id,
    seat_id,
    price_cents
)

SELECT
    s.id,
    r.row_name || n.seat_no,

    CASE
        WHEN r.row_name = 'A' THEN 15000
        WHEN r.row_name = 'B' THEN 20000
        WHEN r.row_name = 'C' THEN 30000
        WHEN r.row_name = 'D' THEN 40000
    END

FROM shows s

CROSS JOIN unnest(
    ARRAY['A', 'B', 'C', 'D']
) AS r(row_name)

CROSS JOIN generate_series(
    1, 20
) AS n(seat_no)

WHERE s.event_id BETWEEN 2 AND 7

ON CONFLICT (show_id, seat_id) DO NOTHING;

COMMIT;
