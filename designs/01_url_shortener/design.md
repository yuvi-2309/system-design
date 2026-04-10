# Design: URL Shortener (TinyURL)

## 1. Requirements

### Functional

- Shorten a long URL to a short URL
- Redirect short URL to original long URL
- Optional: custom short URLs
- Optional: URL expiration
- Optional: analytics (click count)

### Non-Functional

- **Low latency**: Redirect in < 100ms
- **High availability**: 99.99% uptime (redirects must always work)
- **Consistency**: No duplicate short URLs
- **Scale**: 100M new URLs/day, 1B redirects/day

---

## 2. Estimation

```
Write QPS:  100M / 100K = 1,000 QPS
Read QPS:   1B / 100K   = 10,000 QPS (10:1 read:write)
Peak Read:  30,000 QPS

Storage (per URL): ~500 bytes (short_url + long_url + metadata)
Daily storage:     100M × 500B = 50 GB/day
5-year storage:    50 GB × 1825 = ~91 TB
With replication:  ~270 TB

Cache (80/20):     200M unique daily × 500B × 20% = 20 GB → Redis
```

---

## 3. API Design

```
POST /api/v1/urls
  Request:  { "long_url": "https://...", "expiry": "2026-12-31" }
  Response: { "short_url": "https://tiny.url/abc123", "created_at": "..." }

GET /{short_code}
  Response: 301 Redirect to long_url
  Headers:  Location: https://original-long-url.com/...

GET /api/v1/urls/{short_code}/stats
  Response: { "clicks": 12345, "created_at": "...", "long_url": "..." }
```

---

## 4. High-Level Design

```
                    ┌─────────┐
                    │  Client  │
                    └────┬─────┘
                         │
                    ┌────▼─────┐
                    │   CDN    │ (cached redirects)
                    └────┬─────┘
                         │
                    ┌────▼─────────────┐
                    │  Load Balancer   │
                    └────┬─────────────┘
                         │
                    ┌────▼─────────────┐
                    │   API Servers    │
                    └────┬───────┬─────┘
                         │       │
                    ┌────▼──┐ ┌──▼──────────┐
                    │ Redis │ │  Database    │
                    │ Cache │ │  (NoSQL)     │
                    └───────┘ └──────────────┘
```

### Database Schema

```
urls:
  id:          BIGINT (PK)
  short_code:  VARCHAR(7) (UNIQUE INDEX)
  long_url:    TEXT
  user_id:     BIGINT (nullable)
  created_at:  TIMESTAMP
  expires_at:  TIMESTAMP (nullable)
  click_count: BIGINT (default 0)
```

**Database Choice**: NoSQL (DynamoDB/Cassandra) — simple key-value lookups, high throughput, no complex queries.

---

## 5. Deep Dive

### Short URL Generation

#### Option A: Base62 Encoding

```
Characters: [a-z, A-Z, 0-9] = 62 characters
7 characters → 62^7 = 3.5 trillion unique URLs

ID Generator → Base62 encode → short_code
Counter: 1000 → base62 → "g8"
Counter: 123456789 → base62 → "8M0kX"

Pad to 7 chars: "008M0kX"
```

**Pros**: No collision, sequential
**Cons**: Predictable (security concern)

#### Option B: Hash-Based (MD5/SHA256)

```
hash = MD5(long_url) → take first 7 chars of base62
collision? → append counter and re-hash
```

**Pros**: Same URL always gets same short code
**Cons**: Collisions possible, need collision handling

#### Option C: Pre-Generated Keys

```
Key Generation Service:
  Pre-generate millions of unique 7-char codes
  Store in a database table
  On request: claim next available code

Used Keys DB:  [abc1234, def5678, ...]  (mark as used)
Unused Keys DB: [xyz9876, ghi3210, ...]  (claim one)
```

**Pros**: No collision, fast (pre-computed)
**Cons**: Extra service, needs key recovery on failure

#### Recommendation: **Counter-based with Base62** using a distributed ID generator (Snowflake-like)

### Unique ID Generation (for Counter Approach)

```
[App Server] → [ID Generator Service]
                ├── Range: Server 1 gets IDs 1-1M
                ├── Range: Server 2 gets IDs 1M-2M
                └── Range: Server 3 gets IDs 2M-3M
```

- Each server gets a range of IDs
- No coordination needed (no collisions)
- When range exhausted, request new range from ZooKeeper/DB

### Redirect Flow

```
GET /abc1234

1. Check Redis cache → HIT → 301 Redirect
2. Cache MISS → Query DB → Store in cache → 301 Redirect
```

#### 301 vs 302 Redirect

| Code | Type | Behavior | Use When |
|------|------|----------|----------|
| 301 | Permanent | Browser caches, won't hit server next time | Don't need analytics |
| 302 | Temporary | Browser always hits server | Need click tracking |

**Recommendation**: 302 if analytics needed, 301 for pure shortening.

### Caching Strategy

- **Cache-aside** with Redis
- **Key**: short_code → long_url
- **TTL**: 24 hours for most URLs, longer for popular ones
- **Eviction**: LRU
- Cache hit rate expected: 80%+ (most redirects are for popular URLs)

### Database Sharding

```
Shard key: short_code (hash-based)
shard = hash(short_code) % num_shards

Why short_code?
  - Every lookup uses short_code
  - Even distribution with hash
  - No cross-shard queries needed
```

---

## 6. Trade-Offs

| Decision | Choice | Alternative | Why |
|----------|--------|-------------|-----|
| Database | NoSQL (DynamoDB) | PostgreSQL | Simple key-value, high throughput |
| ID generation | Counter + Base62 | Hash-based | No collisions, predictable length |
| Redirect code | 302 | 301 | Need analytics tracking |
| Cache | Redis with 24h TTL | No cache | 80/20 rule, reduce DB load |
| Short code length | 7 characters | 6 or 8 | 3.5T URLs, sufficient for decades |

---

## 7. Scaling & Reliability

- **Read scaling**: Cache + read replicas
- **Write scaling**: Sharded NoSQL + pre-generated keys
- **Availability**: Multi-AZ deployment, DB replication
- **Rate limiting**: Prevent abuse (per IP, per user)
- **Monitoring**: Track redirect latency, cache hit rate, error rate
