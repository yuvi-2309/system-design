# API Design Patterns

## Pattern 1: API Gateway Pattern

### Architecture

```
Mobile App  ─┐
Web App     ─┤──→ [API Gateway] → Service A
Partner API ─┘                  → Service B
                                → Service C
```

### Responsibilities

- Routing, auth, rate limiting, caching, transformation
- Single entry point for all clients
- Different gateways for different clients (BFF pattern)

---

## Pattern 2: Backend for Frontend (BFF)

### Problem

Mobile and web clients need different API shapes.

### Solution

```
Mobile App → [Mobile BFF] → Optimized mobile responses
Web App    → [Web BFF]    → Optimized web responses
Both BFFs  → [Shared Backend Services]
```

### When to Use

- Mobile needs compact payloads
- Web needs different data aggregation
- Different teams own different frontends

---

## Pattern 3: Pagination Patterns

### For Infinite Scroll

```
GET /feed?cursor=abc123&limit=20
Response: { "items": [...], "next_cursor": "def456" }
```

### For Page Numbers

```
GET /users?page=3&per_page=25
Response: { "items": [...], "total": 250, "page": 3, "per_page": 25 }
```

### For Large Data Export

```
GET /reports/large-dataset
  → Start async job → return job_id
GET /jobs/{job_id}/status
  → { "status": "completed", "download_url": "https://..." }
```

---

## Pattern 4: Idempotency Pattern

### Architecture

```
Client → POST /orders (Idempotency-Key: "uuid-123")
Server:
  1. Lookup "uuid-123" in idempotency store
  2. Found → return cached response
  3. Not found → process → store response with key → return
```

### Implementation

```
Idempotency Store (Redis/DB):
  Key: "uuid-123"
  Value: { status: 201, body: { order_id: 456 } }
  TTL: 24 hours
```

---

## Pattern 5: Bulk Operations

### Problem

Processing items one-by-one is slow (N API calls).

### Solution: Batch API

```
POST /users/bulk
[
  { "action": "create", "data": { "name": "Alice" } },
  { "action": "create", "data": { "name": "Bob" } },
  { "action": "update", "id": 123, "data": { "name": "Charlie" } }
]

Response:
[
  { "status": 201, "data": { "id": 1 } },
  { "status": 201, "data": { "id": 2 } },
  { "status": 200, "data": { "id": 123 } }
]
```

### When to Use

- Import operations
- Batch updates
- Mobile apps (reduce network round trips)

---

## Pattern 6: Long-Running Operations (Async API)

### Architecture

```
POST /reports/generate → 202 Accepted { "job_id": "abc" }
GET  /jobs/abc         → { "status": "processing", "progress": 45 }
GET  /jobs/abc         → { "status": "completed", "result_url": "..." }
```

### Alternatives for Notification

| Method | How |
|--------|-----|
| Polling | Client checks `/jobs/{id}` periodically |
| Webhooks | Server calls client's URL when done |
| WebSocket | Server pushes status update |
| SSE | Server streams progress updates |

---

## Pattern 7: HATEOAS (Hypermedia)

### Concept

API responses include links to related actions/resources.

```json
GET /orders/123
{
  "id": 123,
  "status": "pending",
  "links": {
    "self": "/orders/123",
    "cancel": "/orders/123/cancel",
    "payment": "/orders/123/payment",
    "items": "/orders/123/items"
  }
}
```

### Benefits

- Client discovers available actions dynamically
- API evolution without breaking clients
- Self-documenting

---

## Pattern 8: API Versioning Strategy

### Recommended Approach

```
/v1/users     → Original API
/v2/users     → Breaking changes

Internal routing:
  /v1/* → v1 service (maintained, deprecated)
  /v2/* → v2 service (current)
```

### Deprecation Flow

```
1. Release v2 alongside v1
2. Add "Sunset" header to v1 responses
   Sunset: Sat, 01 Jan 2025 00:00:00 GMT
3. Notify consumers with migration guide
4. After sunset date, return 410 Gone for v1
```

---

## Pattern 9: Error Handling Pattern

### Consistent Error Format

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request parameters",
    "details": [
      { "field": "email", "message": "Must be a valid email address" },
      { "field": "age", "message": "Must be a positive integer" }
    ],
    "request_id": "req-abc-123"
  }
}
```

### Error Code Mapping

| HTTP Status | Error Code | Meaning |
|------------|-----------|---------|
| 400 | VALIDATION_ERROR | Bad request data |
| 401 | UNAUTHORIZED | Missing/invalid auth |
| 403 | FORBIDDEN | Insufficient permissions |
| 404 | NOT_FOUND | Resource doesn't exist |
| 409 | CONFLICT | Duplicate/conflicting state |
| 429 | RATE_LIMITED | Too many requests |
| 500 | INTERNAL_ERROR | Server bug |
| 503 | SERVICE_UNAVAILABLE | Temporary overload |

---

## Pattern 10: Rate Limiting Patterns

### Per-User Rate Limiting

```
User A: X-RateLimit-Limit: 100/min
User B: X-RateLimit-Limit: 1000/min (premium tier)
```

### Token Bucket Implementation (Redis)

```
Key: ratelimit:{user_id}
MULTI
  tokens = GET key
  if tokens > 0: DECR key → allow
  else: reject
EXEC

Refill: INCR key periodically (or use Redis TTL trick)
```

### Distributed Rate Limiting

```
API Server 1 ─┐
API Server 2 ─┤──→ [Redis] ← centralized counter
API Server 3 ─┘
```

- Shared Redis for accurate global counting
- Local counters + sync for approximate (less Redis load)
