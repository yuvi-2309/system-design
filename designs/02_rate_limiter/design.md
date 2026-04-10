# Design: Rate Limiter

## 1. Requirements

### Functional

- Limit number of requests a client can send in a time window
- Support different rate limits per user/IP/API key
- Return appropriate error (429) when limit exceeded
- Support multiple granularities (per second, minute, hour)

### Non-Functional

- **Low latency**: Decision in < 1ms (on critical path)
- **High availability**: Limiter failure should not block requests
- **Accuracy**: Minimize both false positives and false negatives
- **Distributed**: Work across multiple API servers
- **Scalable**: Handle millions of users

---

## 2. Estimation

```
Users:           50 million
Active users:    5 million (10% online at any time)
Avg QPS:         200,000
Peak QPS:        600,000

Per-user counter: ~20 bytes (user_id + count + timestamp)
Active counters:  5M × 20B = 100 MB → fits in single Redis
Redis ops:        600K × 2 (read+write) = 1.2M ops/s → 12 Redis nodes
```

---

## 3. API Design

```
# Rate limit info in response headers
HTTP/1.1 200 OK
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 42
X-RateLimit-Reset: 1625097600

# When rate limited
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
Retry-After: 30
```

---

## 4. High-Level Design

```
                    ┌─────────┐
                    │  Client  │
                    └────┬─────┘
                         │
                    ┌────▼─────────────┐
                    │  API Gateway /   │
                    │  Load Balancer   │
                    └────┬─────────────┘
                         │
                    ┌────▼─────────────┐
                    │  Rate Limiter    │◄──── Rules Config DB
                    │  Middleware      │         │
                    └────┬───────┬─────┘     (rules cached)
                         │       │
                    ┌────▼──┐    │
                    │ Redis │    │
                    │ Cache │    │
                    └───────┘    │
                         ┌───────▼──────┐
                         │  API Servers  │
                         └──────────────┘
```

### Where to Place Rate Limiter

| Location | Pros | Cons |
|----------|------|------|
| **Client-side** | Reduces server load | Easily bypassed |
| **API Gateway** | Centralized, managed | Less flexible |
| **Server middleware** | Flexible, custom logic | Per-server state issue |
| **Sidecar proxy** | Clean separation | Extra hop |

**Recommendation**: API Gateway or middleware + Redis (centralized state).

---

## 5. Deep Dive: Rate Limiting Algorithms

### Algorithm 1: Token Bucket

```
Configuration:
  bucket_size = 10 (max tokens)
  refill_rate = 1 token/second

State per user:
  tokens = 10
  last_refill = timestamp

On request:
  1. Calculate tokens to add since last_refill
     new_tokens = (now - last_refill) × refill_rate
  2. tokens = min(bucket_size, tokens + new_tokens)
  3. if tokens >= 1:
       tokens -= 1   → ALLOW
     else:
       → REJECT (429)
  4. Update last_refill = now
```

**Pros**: Allows bursts (up to bucket size), smooth average rate
**Cons**: Two parameters to tune
**Used by**: Amazon API Gateway, Stripe

### Algorithm 2: Leaking Bucket

```
Configuration:
  bucket_size = 10 (queue capacity)
  outflow_rate = 1 request/second

On request:
  1. if queue is full → REJECT
  2. else → add to queue

Processing:
  Pull from queue at fixed outflow_rate
```

**Pros**: Smooth output rate, predictable processing
**Cons**: Burst of requests fills queue, recent requests may be dropped
**Used by**: Shopify

### Algorithm 3: Fixed Window Counter

```
Configuration:
  window_size = 60 seconds
  limit = 100 requests

State: counter per time window
  key: user_123:window_202601101200  → count

On request:
  1. Get current window key
  2. counter = INCR key
  3. if first request: SET key expiry = window_size
  4. if counter > limit → REJECT
  5. else → ALLOW
```

**Pros**: Simple, memory efficient
**Cons**: Burst at window boundary (200 req possible: 100 at end of window1 + 100 at start of window2)

### Algorithm 4: Sliding Window Log

```
State: sorted set of timestamps per user
  user_123: [t1, t2, t3, t4, ...]

On request:
  1. Remove timestamps older than (now - window_size)
  2. Count remaining timestamps
  3. if count < limit → ADD timestamp → ALLOW
  4. else → REJECT
```

**Pros**: Very accurate
**Cons**: Memory intensive (stores every timestamp)

### Algorithm 5: Sliding Window Counter (Recommended)

```
Combines fixed window + sliding window for efficiency.

State:
  previous_window_count = 80
  current_window_count = 30
  window_size = 60 seconds
  current position = 25 seconds into window

Weighted count = prev_count × ((60-25)/60) + curr_count
               = 80 × 0.583 + 30
               = 46.67 + 30
               = 76.67

if weighted_count < limit (100) → ALLOW
```

**Pros**: Memory efficient, good accuracy, no boundary spike
**Cons**: Approximate (not exact)
**Used by**: Most production systems

### Algorithm Comparison

| Algorithm | Memory | Accuracy | Burst | Complexity |
|-----------|--------|----------|-------|-----------|
| Token Bucket | Low | Good | Allows | Medium |
| Leaking Bucket | Low | Good | Smoothed | Low |
| Fixed Window | Low | Boundary issue | Boundary | Low |
| Sliding Log | High | Exact | No | Medium |
| Sliding Counter | Low | Very good | Controlled | Medium |

---

## 6. Distributed Rate Limiting

### Challenge

Multiple API servers need to share rate limit state.

### Solution: Centralized Redis

```
API Server 1 ─┐
API Server 2 ─┤──→ [Redis Cluster] ← single source of truth
API Server 3 ─┘
```

### Redis Implementation (Sliding Window Counter)

```
MULTI
  # Current window
  current_key = "ratelimit:{user_id}:{current_window}"
  INCR current_key
  EXPIRE current_key 120  (2× window for overlap)
  
  # Get previous window count
  prev_key = "ratelimit:{user_id}:{prev_window}"
  GET prev_key
EXEC

# Calculate weighted count in application
```

### Race Condition: Lua Script

```lua
-- Atomic rate limit check in Redis
local current = redis.call('INCR', KEYS[1])
if current == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
end
if current > tonumber(ARGV[2]) then
  return 0  -- rejected
end
return 1  -- allowed
```

---

## 7. Rate Limiting Rules

### Rule Configuration

```yaml
rules:
  - name: "global"
    limit: 10000
    window: 60s
    key: "global"
    
  - name: "per-user"
    limit: 100
    window: 60s
    key: "user:{user_id}"
    
  - name: "per-ip"
    limit: 30
    window: 60s
    key: "ip:{client_ip}"
    
  - name: "per-endpoint"
    limit: 20
    window: 60s
    key: "user:{user_id}:endpoint:{path}"
```

### Rule Priority

Check rules in order: endpoint → user → IP → global

---

## 8. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Algorithm | Sliding Window Counter | Best accuracy/memory balance |
| Storage | Redis | Fast, atomic operations, TTL support |
| Location | API Gateway + middleware | Centralized rules + custom logic |
| Failure mode | Fail open (allow) | Availability over strictness |
| Scope | Distributed (Redis) | Accurate across all servers |

---

## 9. Edge Cases

- **Distributed clock skew**: Use Redis server time, not app server time
- **Race conditions**: Lua scripts for atomic operations
- **Rate limiter failure**: Fail open — allow all requests
- **Multiple rules**: Most restrictive rule wins
- **User spoofing IP**: Use authenticated user ID when available
