# Networking Patterns

## Pattern 1: Request-Response

### Description

The most basic communication pattern. Client sends a request, server processes it, server sends a response.

### When to Use

- CRUD operations
- Synchronous workflows
- Simple client-server interactions

### Architecture

```
Client ──request──> Server
Client <──response── Server
```

### Variants

| Variant | How It Works |
|---------|-------------|
| Synchronous | Client waits (blocks) until response |
| Async with callback | Client continues, callback on response |
| Async with polling | Client periodically checks for result |

---

## Pattern 2: Publish-Subscribe (Pub/Sub)

### Description

Publishers send messages to topics/channels without knowing subscribers. Subscribers receive messages from topics they're interested in.

### When to Use

- Event broadcasting (one-to-many)
- Decoupling producers from consumers
- Fan-out notifications

### Architecture

```
Publisher A ──> [Topic: orders] ──> Subscriber 1
Publisher B ──>                 ──> Subscriber 2
                               ──> Subscriber 3
```

---

## Pattern 3: Push vs Pull

### Push (Server → Client)

- Server sends data when available
- Lower latency, more complex
- Examples: WebSockets, SSE, push notifications

### Pull (Client → Server)

- Client requests data periodically
- Simpler, but wasteful if no new data
- Examples: HTTP polling, RSS feeds

### Hybrid: Long Polling

```
Client ──request──> Server (holds connection open)
                    ... waits for new data ...
Client <──response── Server (responds when data available)
Client ──request──> Server (immediately reconnects)
```

---

## Pattern 4: Connection Pooling

### Description

Maintain a pool of reusable connections instead of creating new ones per request.

### Why It Matters

- TCP handshake = ~1.5 RTT overhead
- TLS handshake = ~2 more RTTs
- Creating connections is expensive

### Implementation

```
Application ──> Connection Pool [conn1, conn2, conn3, ...]
                     │
                     ├── conn1 → Database
                     ├── conn2 → Database
                     └── conn3 → Database
```

### Key Parameters

| Parameter | Description | Typical Value |
|-----------|-------------|---------------|
| Min pool size | Minimum idle connections | 5-10 |
| Max pool size | Maximum total connections | 20-50 |
| Idle timeout | Close idle connections after | 30-60s |
| Max lifetime | Replace connections after | 30 min |

---

## Pattern 5: Circuit Breaker

### Description

Prevent cascading failures by detecting failing services and short-circuiting requests.

### States

```
         success
    ┌──────────────┐
    ▼              │
 [CLOSED] ──failures exceed threshold──> [OPEN]
    ▲                                      │
    │                                   timeout
    │                                      │
    └──────── success ─── [HALF-OPEN] <────┘
              (reset)     (test request)
```

| State | Behavior |
|-------|----------|
| **Closed** | Normal operation, requests pass through |
| **Open** | All requests fail immediately (no network call) |
| **Half-Open** | Allow one test request through |

---

## Pattern 6: Retry with Exponential Backoff

### Description

On transient failures, retry with increasing delays to avoid thundering herd.

### Formula

```
wait_time = base_delay * 2^attempt + random_jitter
```

### Example

| Attempt | Delay (base=1s) | With Jitter |
|---------|-----------------|-------------|
| 1 | 1s | 1.0-1.5s |
| 2 | 2s | 2.0-3.0s |
| 3 | 4s | 4.0-6.0s |
| 4 | 8s | 8.0-12.0s |
| 5 | 16s (cap at 16s) | 16.0-24.0s |

### Key Rules

- **Always add jitter** — Prevents thundering herd
- **Set a max retry count** — Don't retry forever (typically 3-5)
- **Set a max delay cap** — Don't wait too long (typically 30-60s)
- **Only retry transient errors** — 5xx, timeouts, network errors. NOT 4xx

---

## Pattern 7: Bulkhead

### Description

Isolate failures by partitioning resources into pools. Failure in one pool doesn't affect others.

### Example

```
Service A ──> [Thread Pool: 50 threads]  ──> Database A
Service B ──> [Thread Pool: 30 threads]  ──> Database B
Service C ──> [Thread Pool: 20 threads]  ──> External API

If External API is slow → only Service C's pool is exhausted
Database A and B are unaffected
```

---

## Pattern 8: Sidecar / Service Mesh

### Description

Deploy networking concerns (load balancing, service discovery, TLS, observability) as a sidecar proxy alongside each service, managed by a control plane.

### Architecture

```
Pod/Container:
┌───────────────────────┐
│  [Service A]          │
│       ↕               │
│  [Envoy Sidecar]      │ ←── Control Plane (Istio)
└───────────────────────┘
         ↕
┌───────────────────────┐
│  [Service B]          │
│       ↕               │
│  [Envoy Sidecar]      │
└───────────────────────┘
```

### Benefits

- Service code doesn't handle networking
- Consistent observability (metrics, tracing)
- mTLS between all services
- Traffic management (canary, A/B)

---

## Pattern 9: API Gateway

### Description

Single entry point for all client requests. Routes, authenticates, rate-limits, and transforms requests.

### Responsibilities

```
Client → [API Gateway] → Service A
                       → Service B
                       → Service C
```

| Responsibility | Details |
|---------------|---------|
| Routing | Route `/users/*` to User Service |
| Authentication | Verify JWT tokens |
| Rate limiting | 100 req/min per user |
| Response aggregation | Combine multiple service responses |
| Protocol translation | REST → gRPC |
| SSL termination | Handle HTTPS at gateway |
| Caching | Cache frequent responses |

### Examples

- AWS API Gateway
- Kong
- Nginx (configured as gateway)
- Zuul (Netflix)

---

## Pattern 10: Service Discovery

### Description

Automatically detect and locate service instances in a distributed system.

### Client-Side Discovery

```
Client → [Service Registry] → Get list of instances
Client → Choose instance → Send request directly
```

- Client decides which instance to call
- Example: Netflix Eureka + Ribbon

### Server-Side Discovery

```
Client → [Load Balancer] → Routes to healthy instance
                           (LB queries Service Registry)
```

- Load balancer handles routing
- Example: AWS ALB + ECS, Kubernetes Services

### Service Registry Tools

- **Consul** — HashiCorp, supports health checks
- **etcd** — Key-value store (used by Kubernetes)
- **ZooKeeper** — Apache, coordination service
