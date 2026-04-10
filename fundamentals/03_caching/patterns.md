# Caching Patterns

## Pattern 1: Cache-Aside (Most Common)

### Flow

```
App → Check Cache → HIT → Return
                  → MISS → Query DB → Store in Cache → Return
```

### When to Use

- General-purpose caching
- Read-heavy workloads
- Data that can tolerate short staleness

### Implementation Tips

- Always set a TTL (even for "permanent" data)
- Handle cache failures gracefully (fall back to DB)
- Use consistent key naming: `entity:id:field`

---

## Pattern 2: Read-Through + Write-Through

### Flow

```
Read:  App → Cache (auto-fetches from DB on miss) → Return
Write: App → Cache (synchronously writes to DB) → Return
```

### When to Use

- Need strong consistency between cache and DB
- Cache provider supports these modes

---

## Pattern 3: Write-Behind with Batching

### Flow

```
App → Write to Cache → ACK to client
Cache → Queue writes → Batch write to DB (every N seconds)
```

### When to Use

- Very high write throughput
- Can tolerate brief data loss window
- Writes are frequent but DB write is expensive

---

## Pattern 4: Distributed Cache Cluster

### Architecture

```
App Server 1 ─┐
App Server 2 ─┤──→ [Redis Cluster]
App Server 3 ─┘    ├── Node 1 (slots 0-5460)
                    ├── Node 2 (slots 5461-10922)
                    └── Node 3 (slots 10923-16383)
```

### Key Distribution

```
slot = CRC16(key) % 16384
```

- Client knows which node owns the slot
- Auto-redirects if wrong node (MOVED/ASK)

---

## Pattern 5: Multi-Level Cache

### Architecture

```
Request → L1 Cache (in-process, µs) → L2 Cache (Redis, ms) → Database (5-50 ms)
```

| Level | Technology | Latency | Size | Shared |
|-------|-----------|---------|------|--------|
| L1 | HashMap/Caffeine | ~1 µs | Small (MBs) | Per-instance |
| L2 | Redis/Memcached | ~1 ms | Medium (GBs) | Shared |
| L3 | Database cache | ~5 ms | Large | Shared |

### When to Use

- Ultra-low latency requirements
- Very hot data that's accessed thousands of times per second
- Example: Feature flags, config, rate limit counters

---

## Pattern 6: Cache Warming

### Problem

Cold cache after deployment/restart → all requests hit DB.

### Solution

Pre-populate cache with hot data before serving traffic.

```
1. Deploy new instance
2. Load hot keys from DB into cache
3. Start accepting traffic
```

### Strategies

- **Predictive**: Cache keys that were hot before restart
- **Lazy**: Accept briefly higher latency, let cache fill naturally
- **Shadow traffic**: Mirror production reads to warm cache

---

## Pattern 7: Request Coalescing

### Problem

Cache stampede — 1000 concurrent requests for same expired key.

### Solution

Only one request fetches from DB; others wait for the result.

```
Request 1 → Cache MISS → Acquire lock → Fetch from DB → Store in cache
Request 2 → Cache MISS → Wait (lock held) → Read from cache
Request 3 → Cache MISS → Wait (lock held) → Read from cache
```

### Implementation

```python
def get_with_coalescing(key):
    value = cache.get(key)
    if value:
        return value
    
    lock = cache.acquire_lock(f"lock:{key}", timeout=5)
    if lock:
        try:
            # Double-check after acquiring lock
            value = cache.get(key)
            if not value:
                value = db.query(key)
                cache.set(key, value, ttl=300)
        finally:
            lock.release()
    else:
        # Wait and retry
        time.sleep(0.1)
        value = cache.get(key)
    
    return value
```

---

## Pattern 8: Cache-Aside with Events

### Flow

```
Write Path: App → Write DB → Publish event → Consumer invalidates cache
Read Path:  App → Read cache → MISS → Read DB → Store in cache
```

### Why Better Than Dual Write

- Single source of truth (DB)
- Eventually consistent cache (not inconsistent)
- If event publish fails, cache just has stale data with TTL

---

## Pattern 9: Session Store Pattern

### Problem

Stateful sessions in a stateless app (multiple instances).

### Solution

```
User → Load Balancer → Any App Server → Redis (session store)
```

- Session data stored in Redis (not on app server)
- Any app instance can serve any request
- TTL = session timeout

---

## Pattern 10: Leaderboard / Counting Pattern

### Problem

Real-time ranking or counting across many events.

### Solution

Use Redis Sorted Sets.

```
ZADD leaderboard 100 "player_1"
ZADD leaderboard 250 "player_2"
ZADD leaderboard 175 "player_3"

ZREVRANGE leaderboard 0 9  → Top 10 players
ZRANK leaderboard "player_1" → Player's rank
ZINCRBY leaderboard 50 "player_1" → Add 50 points
```

### When to Use

- Real-time leaderboards
- Rate limiting counters
- Trending/hot items
