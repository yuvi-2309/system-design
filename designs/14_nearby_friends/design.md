# Design: Nearby Friends / Proximity Service

## 1. Requirements

### Functional

- Show friends who are nearby (within X km)
- Update location periodically (every 30 seconds)
- Show friend's distance and last known location
- Privacy controls (opt-in/out)

### Non-Functional

- **Low latency**: Nearby list updates in < 1 second
- **Scale**: 100M DAU, 10% using feature = 10M concurrent
- **Battery efficient**: Minimize GPS polling frequency
- **Privacy**: Only show to approved friends, no precise location stored long-term

---

## 2. Estimation

```
Concurrent users with feature: 10M
Location updates: every 30s → 10M / 30 = 333,000 updates/sec
Avg friends per user: 400, nearby friends: ~10
Nearby queries: triggered by location update → 333,000/sec

Location data: (user_id: 8B, lat: 8B, lng: 8B, timestamp: 8B) = 32 bytes
Active locations: 10M × 32B = 320 MB → fits in memory
```

---

## 3. High-Level Design

```
         ┌──────────────┐
         │  Mobile App  │ (sends location every 30s)
         └──────┬───────┘
                │
         ┌──────▼────────────┐
         │  WebSocket Server │
         └──────┬────────────┘
                │
         ┌──────▼────────────┐          ┌────────────────┐
         │  Location Service │ ────────▶│ Location Cache  │
         └──────┬────────────┘          │ (Redis)        │
                │                       └────────────────┘
         ┌──────▼────────────┐
         │  Proximity        │
         │  Calculator       │
         └──────┬────────────┘
                │
         ┌──────▼────────────┐
         │  Pub/Sub          │ (Redis Pub/Sub or Kafka)
         │  (per-user channel)│
         └───────────────────┘
```

---

## 4. Deep Dive

### Location Update Flow

```
1. User A's phone sends location update via WebSocket
2. Server updates Location Cache: user_A → (lat, lng, timestamp)
3. Server gets User A's friend list
4. For each friend who has feature enabled:
   a. Get friend's location from cache
   b. Calculate distance
   c. If within threshold (e.g., 5 km):
      → Publish "User A is nearby" to friend's channel
5. Friend's WebSocket receives notification
```

### Proximity Calculation

#### Approach 1: Brute Force (per user)

```
For each location update from User A:
  For each friend of A:
    distance = haversine(A.location, friend.location)
    if distance < threshold: notify
```

- With 400 friends: 400 distance calculations per update
- 333K × 400 = 133M calculations/sec → expensive but doable with optimization

#### Approach 2: Geohash-Based

```
Geohash User A's location: "9q8yyk8"

Nearby cells: "9q8yyk8" + 8 surrounding cells
  "9q8yyk9", "9q8yyk2", "9q8yykd", ...

Redis:
  geohash_cell:{9q8yyk8} → Set of user_ids in this cell

For nearby check:
  1. Get User A's geohash cells (9 cells total)
  2. Get all users in those cells
  3. Intersect with friend list
  4. Calculate exact distance for candidates
```

#### Haversine Formula

```
d = 2r × arcsin(√(sin²(Δlat/2) + cos(lat1)×cos(lat2)×sin²(Δlng/2)))

r = Earth's radius (6,371 km)
Δlat = lat2 - lat1
Δlng = lng2 - lng1
```

### Pub/Sub for Real-Time Updates

```
Each active user subscribes to their own channel:
  subscribe("user_123_nearby")

When a nearby friend is detected:
  publish("user_123_nearby", { 
    friend_id: 456, 
    distance: 0.8,
    last_seen: "2 min ago"
  })
```

Using Redis Pub/Sub or dedicated message broker.

### Location Cache (Redis)

```
Per-user location:
  Key: location:{user_id}
  Value: { lat, lng, timestamp }
  TTL: 10 minutes (auto-expire if user stops updating)

Geohash index:
  Key: geohash:{cell}
  Value: Set of user_ids
  → On location update: remove from old cell, add to new cell
  → SREM geohash:old_cell user_123
  → SADD geohash:new_cell user_123
```

### Privacy

```
Settings:
  - Feature on/off
  - Duration: "Share for 1 hour" / "Always"
  - Friends: "All friends" / "Selected friends"
  - Precision: "Approximate area" / "Exact location"

Never store location history permanently
Auto-expire: stop sharing after set duration
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Real-time protocol | WebSocket | Bidirectional, low overhead |
| Location store | Redis (in-memory) | 320 MB fits easily, fast lookups |
| Proximity | Geohash filtering + Haversine | Reduces candidates, exact distance |
| Notification | Redis Pub/Sub | Low latency, per-user channels |
| Update frequency | 30 seconds | Balance accuracy vs battery/bandwidth |
