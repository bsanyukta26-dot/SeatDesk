
-- =========================================
-- R1: Booking summary for every route
-- Exclude cancelled bookings
-- =========================================

SELECT
    r.origin,
    r.destination,
    COUNT(b.id) AS bookings,
    COALESCE(SUM(b.seats), 0) AS seats,
    COALESCE(SUM(b.amount_inr), 0) AS amount_inr
FROM routes AS r
LEFT JOIN trips AS t
    ON t.route_id = r.id
LEFT JOIN bookings AS b
    ON b.trip_id = t.id
    AND b.status != 'cancelled'
GROUP BY
    r.id,
    r.origin,
    r.destination;


-- =========================================
-- R2: Bus types with booking amount > 60000
-- Exclude cancelled bookings
-- =========================================

SELECT
    t.bus_type,
    SUM(b.amount_inr) AS amount_inr
FROM bookings AS b
JOIN trips AS t
    ON t.id = b.trip_id
WHERE b.status != 'cancelled'
GROUP BY t.bus_type
HAVING SUM(b.amount_inr) > 60000;


-- =========================================
-- R3: Trips with no bookings of any status
-- =========================================

SELECT
    t.id,
    r.origin,
    r.destination,
    COUNT(b.id) AS bookings
FROM trips AS t
JOIN routes AS r
    ON r.id = t.route_id
LEFT JOIN bookings AS b
    ON b.trip_id = t.id
GROUP BY
    t.id,
    r.origin,
    r.destination
HAVING COUNT(b.id) = 0;


-- =========================================
-- R4: Held bookings created before 08:45
-- on 1 December 2026
-- =========================================

SELECT
    id,
    created_at
FROM bookings
WHERE status = 'held'
    AND created_at < '2026-12-01 08:45:00';


-- =========================================
-- R5: Ledger totals by entry type
-- =========================================

SELECT
    entry_type,
    COUNT(id) AS entries,
    SUM(amount_inr) AS amount_inr
FROM ledger
GROUP BY entry_type;
