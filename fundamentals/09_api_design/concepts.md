# API Design Concepts

## 1. REST (Representational State Transfer)

### Core Principles

| Principle | Description |
|-----------|-------------|
| **Resource-based** | URLs represent resources: `/users/123` |
| **Stateless** | Each request contains all context needed |
| **Uniform interface** | Standard HTTP methods (GET, POST, PUT, DELETE) |
| **Client-server** | Separation of concerns |
| **Cacheable** | Responses should indicate cacheability |

### URL Design

```
GET    /users              → List users
GET    /users/123          → Get user 123
POST   /users              → Create user
PUT    /users/123          → Replace user 123
PATCH  /users/123          → Partial update user 123
DELETE /users/123          → Delete user 123

GET    /users/123/orders   → List orders for user 123
GET    /users/123/orders/456 → Get order 456 of user 123
```

### Best Practices

- Use nouns, not verbs: `/users` not `/getUsers`
- Use plural nouns: `/users` not `/user`
- Use kebab-case: `/user-profiles` not `/userProfiles`
- Nest for relationships: `/users/123/orders`
- Keep URLs shallow (max 2-3 levels)
- Use query params for filtering: `/users?status=active&sort=name`

### Response Format

```json
// Success
{
  "data": { "id": 123, "name": "John" },
  "meta": { "request_id": "abc-123" }
}

// Error
{
  "error": {
    "code": "USER_NOT_FOUND",
    "message": "User with ID 123 not found",
    "details": []
  }
}
```

---

## 2. Pagination

### Offset-Based

```
GET /users?offset=20&limit=10
```

| Pros | Cons |
|------|------|
| Simple | Slow for large offsets (DB skips rows) |
| Jump to any page | Inconsistent with concurrent inserts |

### Cursor-Based

```
GET /users?cursor=eyJpZCI6MTIzfQ&limit=10
Response: { "data": [...], "next_cursor": "eyJpZCI6MTMzfQ" }
```

| Pros | Cons |
|------|------|
| Consistent with inserts/deletes | Can't jump to arbitrary page |
| Performant (no offset scanning) | Slightly more complex |

### Keyset (Seek) Pagination

```
GET /users?after_id=123&limit=10
SQL: SELECT * FROM users WHERE id > 123 ORDER BY id LIMIT 10
```

- Uses indexed column for efficient seeking
- Best performance for large datasets

### Recommendation

- **Social feeds, infinite scroll** → Cursor-based
- **Admin dashboards, page numbers** → Offset-based
- **Large datasets** → Keyset

---

## 3. Rate Limiting

### Why

- Prevent abuse and DDoS
- Fair usage across clients
- Protect backend resources
- Cost control

### Common Algorithms

#### Token Bucket

```
Bucket capacity: 10 tokens
Refill rate: 1 token/second

Request arrives:
  → Bucket has token? → Consume token → Allow
  → Bucket empty? → Reject (429 Too Many Requests)
```

- Allows bursts up to bucket capacity
- Smooth average rate

#### Sliding Window Log

```
Window: 1 minute
Allowed: 100 requests

Track timestamp of each request
Count requests in last 60 seconds
> 100 → reject
```

- Accurate but memory-intensive

#### Fixed Window Counter

```
Window: 00:00 - 00:01 → counter
12:00:00 - 12:01:00 → 80 requests (limit 100)
12:01:00 - 12:02:00 → 0 (reset)
```

- Simple but boundary spike problem (burst at window edge)

#### Sliding Window Counter

```
Weighted count = (previous_window_count × overlap%) + current_count
```

- Compromises between fixed window and sliding log
- Memory efficient, reasonably accurate

### Rate Limit Headers

```
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1625097600
Retry-After: 30
```

### Rate Limiting Tiers

| Tier | Limit | Scope |
|------|-------|-------|
| Per user/API key | 100 req/min | Authenticated users |
| Per IP | 30 req/min | Unauthenticated |
| Per endpoint | 500 req/min | Specific costly endpoints |
| Global | 10,000 req/min | Entire API |

---

## 4. Authentication & Authorization

### Authentication Methods

| Method | How | Use Case |
|--------|-----|----------|
| **API Key** | Key in header/query param | Server-to-server, public APIs |
| **JWT** | Signed token with claims | Stateless auth, microservices |
| **OAuth 2.0** | Token-based delegation | Third-party access |
| **Session cookie** | Server-side session | Web apps |

### JWT (JSON Web Token)

```
Header.Payload.Signature

Header:  { "alg": "HS256", "typ": "JWT" }
Payload: { "user_id": 123, "role": "admin", "exp": 1625097600 }
Signature: HMACSHA256(base64(header) + "." + base64(payload), secret)
```

### OAuth 2.0 Flow (Authorization Code)

```
1. User → App: "Login with Google"
2. App → Google: Redirect to auth page
3. User → Google: Grant permission
4. Google → App: Authorization code
5. App → Google: Exchange code for access token
6. App → Google API: Use access token
```

---

## 5. Versioning

### URL Versioning

```
GET /v1/users/123
GET /v2/users/123
```

- Most common, most explicit
- Easy to understand and route

### Header Versioning

```
GET /users/123
Accept: application/vnd.myapi.v2+json
```

- Cleaner URLs
- Harder to test (need custom headers)

### Query Parameter

```
GET /users/123?version=2
```

- Flexible
- Less conventional

### Recommendation

**URL versioning (`/v1/`)** — most widely used, easiest for consumers.

---

## 6. Idempotency

### What It Means

Making the same request multiple times produces the same result as making it once.

### Naturally Idempotent

- GET (reading)
- PUT (full replacement)
- DELETE (deleting same resource)

### NOT Naturally Idempotent

- POST (creating — each call creates a new resource)

### Making POST Idempotent

```
POST /payments
Idempotency-Key: "unique-request-id-abc"

Server: Check if "unique-request-id-abc" was already processed
  → Yes → Return cached result
  → No → Process + store result keyed by "unique-request-id-abc"
```

---

## 7. GraphQL

### How It Works

```
# Client specifies exactly what fields they need
query {
  user(id: 123) {
    name
    email
    posts(limit: 5) {
      title
      createdAt
    }
  }
}
```

### Pros vs Cons

| Pros | Cons |
|------|------|
| No over-fetching | Complexity |
| No under-fetching | Caching harder (single endpoint) |
| Self-documenting schema | N+1 query problem |
| Strongly typed | Rate limiting harder |

---

## 8. gRPC

### How It Works

- Uses Protocol Buffers (binary serialization)
- Runs over HTTP/2
- Supports streaming

### Types of Communication

| Type | Flow |
|------|------|
| Unary | Client sends 1 request, gets 1 response |
| Server streaming | Client sends 1 request, gets stream of responses |
| Client streaming | Client sends stream, gets 1 response |
| Bidirectional | Both stream simultaneously |

### When to Use gRPC

- Microservice-to-microservice communication
- Low-latency, high-throughput needs
- Streaming data
- Polyglot environments (codegen for many languages)

---

## 9. Webhooks

### How It Works

```
Setup: App registers callback URL with service
  POST /webhooks { "url": "https://myapp.com/callback", "events": ["payment.completed"] }

Later:
  Event occurs → Service → POST https://myapp.com/callback
                            { "event": "payment.completed", "data": {...} }
```

### Best Practices

- Verify webhook signatures (HMAC)
- Respond with 200 quickly (process async)
- Implement retry logic for failed deliveries
- Support idempotency (duplicate deliveries possible)

---

## 10. API Gateway

### Responsibilities

```
Client → [API Gateway]
            ├── Authentication
            ├── Rate Limiting
            ├── Request Routing
            ├── Load Balancing
            ├── Response Caching
            ├── Request/Response Transformation
            ├── SSL Termination
            └── Logging/Monitoring
               ↓
          [Backend Services]
```

### Examples

| Gateway | Type |
|---------|------|
| AWS API Gateway | Managed |
| Kong | Open Source |
| Nginx | Open Source |
| Zuul (Netflix) | Open Source |
| Envoy | Proxy/Gateway |
