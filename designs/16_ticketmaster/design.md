# Design: Ticketmaster / Booking System

## 1. Requirements

### Functional

- View events and available seats
- Select and reserve seats (time-limited hold)
- Complete booking with payment
- Prevent double-booking (same seat to two people)
- Show real-time seat availability

### Non-Functional

- **Consistency**: No double-booking — CRITICAL
- **High concurrency**: 100K+ users trying to book simultaneously for hot events
- **Low latency**: Seat selection and hold in < 500ms
- **Scale**: 1000 events/day, millions of tickets/day
- **Fairness**: First-come-first-served for seat holds

---

## 2. Estimation

```
Hot event: 100,000 seats, 1M users competing
Average event: 10,000 seats
Events per day: 1000
Tickets sold/day: 5M

Peak QPS (hot event on-sale):
  1M users × 5 requests/sec = 5M QPS for one event
  Duration: 10-15 minutes → then drops

Storage:
  Events: 1000/day × 365 = 365K events/year
  Tickets: 5M/day × 365 = 1.8B tickets/year
```

---

## 3. High-Level Design

```
          ┌──────────┐
          │  Client   │
          └─────┬─────┘
                │
          ┌─────▼──────┐
          │ API Gateway │ (rate limiting, queue for hot events)
          └─────┬──────┘
                │
    ┌───────────┼──────────────┐
    ▼           ▼              ▼
┌────────┐ ┌──────────┐ ┌──────────┐
│ Event  │ │ Booking  │ │ Payment  │
│ Service│ │ Service  │ │ Service  │
└───┬────┘ └─────┬────┘ └─────┬────┘
    │            │            │
    ▼            ▼            ▼
┌────────┐ ┌──────────┐ ┌──────────┐
│ Event  │ │ Seat     │ │ Payment  │
│ DB     │ │ Inventory│ │ Provider │
└────────┘ └──────────┘ └──────────┘
```

---

## 4. Deep Dive

### Seat Reservation: Two-Phase Approach

```
Phase 1: HOLD (temporary reservation)
  - User selects seat → seat status changes: AVAILABLE → HELD
  - Hold expires in 10 minutes (TTL)
  - User sees countdown timer

Phase 2: CONFIRM (payment)
  - User completes payment within hold period
  - seat status: HELD → BOOKED
  - If payment fails or timer expires: HELD → AVAILABLE
```

### Preventing Double-Booking

#### Approach: Optimistic Locking with Version

```sql
-- Attempt to hold a seat
UPDATE seats 
SET status = 'HELD', 
    held_by = :user_id, 
    held_until = NOW() + INTERVAL 10 MINUTE,
    version = version + 1
WHERE seat_id = :seat_id 
  AND status = 'AVAILABLE' 
  AND version = :expected_version;

-- Check: if rows_affected == 1 → success (got the seat)
--        if rows_affected == 0 → someone else got it first
```

#### Approach: SELECT FOR UPDATE (Pessimistic Lock)

```sql
BEGIN;
SELECT * FROM seats WHERE seat_id = :seat_id FOR UPDATE;
-- Row is now locked
-- Check if status == 'AVAILABLE'
UPDATE seats SET status = 'HELD', held_by = :user_id ...;
COMMIT;
```

#### Approach: Redis Distributed Lock

```
SET seat_lock:{event_id}:{seat_id} {user_id} NX EX 600
→ NX: only set if not exists
→ EX 600: auto-expire in 10 minutes
→ Returns OK: user holds the seat
→ Returns nil: seat already held
```

### Hot Event: Virtual Queue

```
Problem: 1M users hitting "buy" at the same moment

Solution: Virtual waiting room

1. Before on-sale time:
   Users join waiting room → get random queue position

2. At on-sale time:
   Release users in batches (1000 at a time)
   Each batch gets 2 minutes to select seats

3. Benefits:
   - Controlled load on booking system
   - Fair (random, not speed-based)
   - Prevents system overload
```

### Seat Inventory

```sql
events:
  event_id:     BIGINT (PK)
  name:         VARCHAR
  venue_id:     BIGINT
  date:         TIMESTAMP
  total_seats:  INT
  
seats:
  seat_id:       BIGINT (PK)
  event_id:      BIGINT (FK)
  section:       VARCHAR
  row:           VARCHAR
  number:        INT
  price:         DECIMAL
  status:        ENUM('AVAILABLE','HELD','BOOKED')
  held_by:       BIGINT (nullable)
  held_until:    TIMESTAMP (nullable)
  booked_by:     BIGINT (nullable)
  version:       INT (for optimistic locking)

bookings:
  booking_id:    BIGINT (PK)
  user_id:       BIGINT
  event_id:      BIGINT
  seat_ids:      JSONB
  total_price:   DECIMAL
  status:        ENUM('PENDING','CONFIRMED','CANCELLED')
  payment_id:    VARCHAR
  created_at:    TIMESTAMP
```

### Hold Expiration (Cleanup)

```
Option 1: Scheduled job (every 30s)
  UPDATE seats SET status = 'AVAILABLE', held_by = NULL
  WHERE status = 'HELD' AND held_until < NOW();

Option 2: Redis TTL + Keyspace notifications
  When key expires → trigger callback → release seat

Option 3: Lazy check
  On read, if held_until < now → treat as AVAILABLE
```

### Availability View (Read Path)

```
Problem: Millions reading availability simultaneously

Solution: Cached availability map
  Redis per event:
    available_count:{event_id}:{section} → count
    
  Seat map rendered from cache (updated on hold/release)
  Full seat-level data only loaded when user selects section
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Concurrency control | Optimistic locking / Redis NX | No double-booking, minimal lock contention |
| Hold timeout | 10 minutes with auto-release | Balance user experience vs fairness |
| Hot events | Virtual queue | Controlled load, fair access |
| Availability | Cached in Redis | Fast reads under extreme load |
| Database | PostgreSQL | ACID guarantees for transactions |
| Hold expiry | Redis TTL + lazy check | Reliable, no missed expirations |
