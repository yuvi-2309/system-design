# API Design Cheatsheet

## REST Quick Rules

- Nouns, not verbs: `/users` not `/getUsers`
- Plural: `/users` not `/user`
- HTTP methods: GET=read, POST=create, PUT=replace, PATCH=update, DELETE=remove
- Status codes: 2xx=success, 4xx=client error, 5xx=server error

## Pagination Decision

| Scenario | Use |
|----------|-----|
| Infinite scroll, feeds | Cursor-based |
| Page numbers, admin UI | Offset-based |
| Large datasets | Keyset (seek) |

## Rate Limiting Algorithms

| Algorithm | Burst | Accuracy | Memory |
|-----------|-------|----------|--------|
| Token Bucket | ✅ | Good | Low |
| Sliding Window | ❌ | Best | High |
| Fixed Window | ✅ (edge) | OK | Low |
| Sliding Counter | Some | Good | Low |

## Auth Methods

| Method | Use Case |
|--------|----------|
| API Key | Server-to-server |
| JWT | Stateless, microservices |
| OAuth 2.0 | Third-party access |
| Session | Traditional web apps |

## API Style Decision

| Style | Best For |
|-------|----------|
| REST | Public APIs, CRUD |
| gRPC | Microservices, streaming |
| GraphQL | Complex queries, mobile |
| WebSocket | Real-time bidirectional |

## Versioning

- **URL**: `/v1/users` (recommended, most common)
- **Header**: `Accept: application/vnd.api.v2+json`
- **Query**: `/users?version=2`

## Idempotency

- GET, PUT, DELETE → naturally idempotent
- POST → use `Idempotency-Key` header

## Status Codes (Must Know)

```
200 OK | 201 Created | 204 No Content
301 Moved | 304 Not Modified
400 Bad Request | 401 Unauthorized | 403 Forbidden
404 Not Found | 409 Conflict | 429 Rate Limited
500 Server Error | 502 Bad Gateway | 503 Unavailable
```

## Rate Limit Headers

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 42
X-RateLimit-Reset: 1625097600
Retry-After: 30
```

## Interview Keywords

- "**RESTful API** with versioned endpoints (`/v1/`)"
- "**Cursor-based pagination** for infinite scroll"
- "**Token bucket** rate limiting at the API gateway"
- "**JWT** for stateless authentication"
- "**Idempotency key** for safe retries on POST"
- "**API Gateway** for routing, auth, and rate limiting"
- "**gRPC** for internal microservice communication"
