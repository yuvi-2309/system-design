# Scaling Concepts

## 1. Vertical vs Horizontal Scaling

### Vertical Scaling (Scale Up)

Add more resources (CPU, RAM, disk) to a single machine.

```
Before: 4 CPU, 16 GB RAM
After:  32 CPU, 128 GB RAM
```

| Pros | Cons |
|------|------|
| Simple — no code changes | Hardware limits (can't scale forever) |
| No distributed system complexity | Single point of failure |
| Works for databases easily | Expensive at high end |
| ACID transactions trivial | Downtime for upgrade |

### Horizontal Scaling (Scale Out)

Add more machines to handle load.

```
Before: 1 server
After:  10 servers behind a load balancer
```

| Pros | Cons |
|------|------|
| Virtually unlimited scaling | Application must be stateless |
| No single point of failure | Distributed system complexity |
| Cost-effective (commodity hardware) | Data consistency challenges |
| Rolling upgrades, no downtime | Network overhead between nodes |

### When to Choose What

| Scenario | Strategy |
|----------|----------|
| Database (early stage) | Vertical first, then read replicas |
| Web/API servers | Horizontal (stateless) |
| Cache | Horizontal (Redis Cluster) |
| Single-threaded app | Vertical first |
| Cost-sensitive at scale | Horizontal (commodity) |

---

## 2. Stateless vs Stateful Services

### Stateless Service

No session data stored on the server. Each request contains all information needed.

```
Request → Any Server → Same Response
```

- Easy to scale horizontally
- Any instance can handle any request
- State stored externally (database, cache, token)

### Stateful Service

Server maintains client state between requests.

```
Request → Must go to SAME Server → Uses stored session
```

- Harder to scale (need sticky sessions or session replication)
- Server failure loses state
- Example: WebSocket connections, in-memory sessions

### Making Services Stateless

| State Type | Externalize To |
|-----------|---------------|
| User sessions | Redis / external session store |
| File uploads | S3 / object storage |
| Cache | Redis / Memcached |
| Configuration | Config service / environment variables |
| Connection state | Token-based auth (JWT) |

---

## 3. Microservices vs Monolith

### Monolith

```
[Single Deployable Unit]
├── User Module
├── Order Module
├── Payment Module
├── Notification Module
└── Shared Database
```

### Microservices

```
[User Service] → Users DB
[Order Service] → Orders DB
[Payment Service] → Payments DB
[Notification Service] → Queue → Email/SMS
   ↕ communicate via API/events ↕
```

### Comparison

| Feature | Monolith | Microservices |
|---------|----------|---------------|
| Deployment | Single unit | Independent services |
| Scaling | Scale everything | Scale individually |
| Technology | One stack | Polyglot |
| Data | Shared DB | DB per service |
| Complexity | Simple initially | Complex infrastructure |
| Team | One team | Multiple teams |
| Latency | In-process calls | Network calls |
| Transactions | ACID (easy) | Saga pattern (complex) |

### When to Use Microservices

- Large team (>20 developers)
- Different scaling needs per component
- Independent deployment needed
- Different technology requirements per service

---

## 4. Database Scaling

### Stage 1: Vertical Scaling

```
Small → Medium → Large DB instance
```

### Stage 2: Read Replicas

```
Primary (writes) → Replica 1 (reads)
                 → Replica 2 (reads)
```

### Stage 3: Caching Layer

```
App → Cache (Redis) → hit? return
                     → miss? → DB → populate cache
```

### Stage 4: Sharding

```
Shard 1: users A-M
Shard 2: users N-Z
```

### Stage 5: Different DBs for Different Needs

```
Transactional data → PostgreSQL
Search → Elasticsearch
Cache → Redis
Analytics → ClickHouse/BigQuery
```

---

## 5. Auto-Scaling

### How It Works

```
Load increases → Metrics (CPU > 70%) → Auto-Scaler → Launch new instances
Load decreases → Metrics (CPU < 30%) → Auto-Scaler → Terminate instances
```

### Scaling Policies

| Type | Description | Example |
|------|-------------|---------|
| **Target tracking** | Maintain a metric target | Keep avg CPU at 60% |
| **Step scaling** | Scale by steps per threshold | CPU 70% → +2, CPU 90% → +5 |
| **Scheduled** | Scale on schedule | Scale up at 9 AM, down at 6 PM |
| **Predictive** | ML-based forecasting | Scale before predicted traffic spike |

### Key Parameters

| Parameter | Description | Typical |
|-----------|-------------|---------|
| Min capacity | Floor of instances | 2 |
| Max capacity | Ceiling of instances | 50 |
| Desired capacity | Target number | Dynamic |
| Cool-down period | Wait between scaling actions | 300s |
| Health check grace | Wait before checking new instance | 120s |

---

## 6. Caching for Scale

### Multi-Level Cache

```
Request → L1 (in-process) → L2 (Redis) → L3 (DB)
```

### What to Cache

| Cache This | Don't Cache This |
|-----------|-----------------|
| Frequently read, rarely written | Rapidly changing data |
| Expensive computations | User-specific private data (carefully) |
| External API responses | Data requiring real-time accuracy |
| Static content / config | Large objects (use CDN instead) |

---

## 7. Async Processing

### Why Async?

Move slow operations out of the request path.

### Synchronous (Slow)

```
User → Upload image → Resize → Generate thumbnails → Update DB → 200 OK
                                                               (5+ seconds)
```

### Asynchronous (Fast)

```
User → Upload image → Queue "process-image" task → 202 Accepted (instant)
                                                        ↓
Background Worker → Resize → Generate thumbnails → Update DB → Notify user
```

### Common Async Patterns

| Pattern | How |
|---------|-----|
| Message queue | Producer → Queue → Consumer |
| Event-driven | Emit event → Subscribers process |
| Batch processing | Collect tasks → Process in batch |
| Webhooks | Callback URL when processing is done |

---

## 8. Data Partitioning Strategies

### Horizontal Partitioning (Sharding)

Split rows across multiple stores.

- By hash: `shard = hash(key) % N`
- By range: `shard_1: A-M, shard_2: N-Z`

### Vertical Partitioning

Split columns into different stores.

- Core fields (id, name) in fast DB
- Large fields (bio, avatar URL) in separate store

### Functional Partitioning

Split by service/feature.

- User data → Users service/DB
- Orders → Orders service/DB

---

## 9. Common Bottlenecks and Solutions

| Bottleneck | Symptom | Solution |
|-----------|---------|----------|
| Single DB | Slow queries, high CPU | Read replicas, caching, sharding |
| App server | High latency, timeouts | Horizontal scaling, load balancer |
| Network I/O | Slow API calls | CDN, edge processing, compression |
| Disk I/O | Slow writes/reads | SSD, caching, async writes |
| Single service | Cascade failures | Circuit breaker, bulkhead |
| Hot partition | Uneven load | Better shard key, caching hot data |

---

## 10. Scaling Numbers to Know

### Single Server Limits (Approximate)

| Resource | Capacity |
|----------|----------|
| Web server (Nginx) | ~10,000-50,000 concurrent connections |
| App server | ~500-2,000 requests/sec (depends on work) |
| PostgreSQL | ~5,000-10,000 queries/sec (simple) |
| Redis | ~100,000 ops/sec |
| Kafka broker | ~100,000-500,000 messages/sec |

### Scaling Milestones

| Users | Architecture |
|-------|-------------|
| 1-1K | Single server (app + DB) |
| 1K-10K | Separate app + DB servers, add cache |
| 10K-100K | Load balancer, multiple app servers, read replicas |
| 100K-1M | CDN, sharding, microservices, message queues |
| 1M-10M | Multi-region, advanced caching, CQRS |
| 10M+ | Global LB, edge computing, custom solutions |
