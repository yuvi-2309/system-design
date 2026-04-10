# Caching Concepts

## 1. What Is Caching?

Storing frequently accessed data in a fast-access layer to reduce latency and load on the primary data store.

### Cache Hierarchy

```
Client Cache (browser) → CDN → Application Cache (Redis) → Database
← fastest, smallest                          slowest, largest →
```

---

## 2. Where to Cache

| Layer | What | Example |
|-------|------|---------|
| **Client-side** | HTTP responses, assets | Browser cache, mobile app cache |
| **CDN** | Static content, media | CloudFront, Cloudflare, Akamai |
| **API Gateway** | API responses | AWS API Gateway cache |
| **Application** | In-process data | HashMap, Guava Cache |
| **Distributed Cache** | Shared data across instances | Redis, Memcached |
| **Database** | Query results | MySQL query cache, materialized views |

---

## 3. Cache Strategies (Read)

### Cache-Aside (Lazy Loading)

```
1. App checks cache
2. Cache HIT → return data
3. Cache MISS → query DB → store in cache → return data
```

- **Pros**: Only caches what's requested, cache failure doesn't break reads
- **Cons**: Cache miss = 3 network calls, stale data possible
- **Best for**: General purpose, read-heavy workloads

### Read-Through

```
1. App reads from cache
2. Cache MISS → cache fetches from DB automatically → returns data
```

- **Pros**: Simpler app code — cache handles DB reads
- **Cons**: Cache library must support it
- **Best for**: When cache library provides this feature

---

## 4. Cache Strategies (Write)

### Write-Through

```
1. App writes to cache
2. Cache synchronously writes to DB
3. Return success
```

- **Pros**: Cache always consistent with DB
- **Cons**: Higher write latency (two writes)
- **Best for**: Data that must be consistent

### Write-Behind (Write-Back)

```
1. App writes to cache
2. Cache acknowledges immediately
3. Cache asynchronously writes to DB (batched)
```

- **Pros**: Low write latency, batch writes to DB
- **Cons**: Data loss risk if cache crashes before DB write
- **Best for**: Write-heavy workloads where slight data loss is acceptable

### Write-Around

```
1. App writes directly to DB (bypasses cache)
2. Cache populated on next read (cache-aside)
```

- **Pros**: Cache not polluted by writes that aren't re-read
- **Cons**: Cache miss on first read after write
- **Best for**: Data that's written but not frequently re-read

---

## 5. Cache Eviction Policies

| Policy | Description | Use Case |
|--------|-------------|----------|
| **LRU** (Least Recently Used) | Evict the item not accessed for longest | General purpose (most common) |
| **LFU** (Least Frequently Used) | Evict the item with fewest accesses | Hot items stay cached |
| **FIFO** (First In First Out) | Evict oldest item | Simple, predictable |
| **TTL** (Time To Live) | Auto-expire after duration | Time-sensitive data |
| **Random** | Evict random item | Simple, surprisingly effective |

### LRU Implementation

```
HashMap (O(1) lookup) + Doubly Linked List (O(1) eviction)

Most Recent ← [A] ↔ [B] ↔ [C] ↔ [D] → Least Recent
                                          (evict this)
On access: move to front
On insert (full): remove tail, insert at front
```

---

## 6. Redis

### What It Is

In-memory data structure store — used as cache, database, message broker, and queue.

### Data Structures

| Structure | Use Case | Commands |
|-----------|----------|----------|
| **String** | Simple cache, counters | GET, SET, INCR |
| **Hash** | Object storage (user profiles) | HGET, HSET, HGETALL |
| **List** | Queues, recent items | LPUSH, RPOP, LRANGE |
| **Set** | Unique items, tags | SADD, SMEMBERS, SINTER |
| **Sorted Set** | Leaderboards, rankings | ZADD, ZRANGE, ZRANK |
| **Stream** | Event log, messaging | XADD, XREAD, XGROUP |

### Redis Cluster

```
[Master 1] → [Replica 1a]
    Slots: 0-5460
[Master 2] → [Replica 2a]
    Slots: 5461-10922
[Master 3] → [Replica 3a]
    Slots: 10923-16383
```

- 16,384 hash slots distributed across masters
- Automatic failover: replica promoted if master fails

### Redis Persistence

| Mode | How | Durability | Performance |
|------|-----|-----------|-------------|
| **RDB** | Periodic snapshots | Minutes of data loss | Fast |
| **AOF** | Log every write | 1 second of data loss | Slower |
| **RDB + AOF** | Both | Best durability | Balanced |

---

## 7. Memcached vs Redis

| Feature | Memcached | Redis |
|---------|-----------|-------|
| Data types | String only | Strings, lists, sets, hashes, sorted sets |
| Persistence | ❌ | ✅ (RDB, AOF) |
| Replication | ❌ | ✅ |
| Clustering | Client-side | Built-in (Redis Cluster) |
| Pub/Sub | ❌ | ✅ |
| Scripting | ❌ | Lua scripts |
| Multithreaded | ✅ | Single-threaded (mostly) |
| Best for | Simple caching | Caching + more |

---

## 8. Cache Invalidation

The hardest problem in caching: keeping cache data fresh.

### Strategies

| Strategy | How | Trade-off |
|----------|-----|-----------|
| **TTL-based** | Set expiry time on cache entries | Simple, but stale within TTL window |
| **Event-based** | Invalidate on write/update events | Fresh data, more complex |
| **Version-based** | Cache key includes version number | Clean, requires version tracking |
| **Active refresh** | Background job refreshes before expiry | Always warm cache, extra load |

### Common Pattern: Cache-Aside + TTL

```python
def get_user(user_id):
    # 1. Check cache
    cached = redis.get(f"user:{user_id}")
    if cached:
        return deserialize(cached)
    
    # 2. Cache miss — fetch from DB
    user = db.query("SELECT * FROM users WHERE id = ?", user_id)
    
    # 3. Populate cache with TTL
    redis.setex(f"user:{user_id}", 300, serialize(user))  # 5 min TTL
    
    return user
```

---

## 9. Cache Problems

### Cache Stampede (Thundering Herd)

**Problem**: Popular key expires → many concurrent requests hit DB simultaneously.

**Solutions**:

- **Locking**: Only first request fetches from DB, others wait
- **Early refresh**: Refresh cache before expiry
- **Stale-while-revalidate**: Serve stale, refresh in background

### Cache Penetration

**Problem**: Requests for non-existent keys always miss cache → hit DB.

**Solutions**:

- **Cache null values**: Store "NOT_FOUND" with short TTL
- **Bloom filter**: Check if key possibly exists before querying

### Cache Avalanche

**Problem**: Many cache keys expire simultaneously → massive DB load.

**Solutions**:

- **Staggered TTLs**: Add random jitter to expiry times
- **Never expire hot keys**: Refresh in background instead
- **Circuit breaker**: Protect DB from overload

---

## 10. CDN as a Cache

### Static Content Caching

```
User → CDN Edge (cache HIT) → Return cached asset
                (cache MISS) → Origin server → Cache + Return
```

### Cache-Control Headers

| Header | Meaning |
|--------|---------|
| `Cache-Control: public, max-age=86400` | Cache for 1 day, any cache can store |
| `Cache-Control: private, max-age=3600` | Cache for 1 hour, only browser cache |
| `Cache-Control: no-cache` | Must revalidate with origin |
| `Cache-Control: no-store` | Never cache |
| `ETag: "abc123"` | Content fingerprint for validation |
