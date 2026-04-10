# Scaling Patterns

## Pattern 1: Horizontal Scaling with Load Balancer

### Architecture

```
Client → [Load Balancer]
          ├── App Server 1 (stateless)
          ├── App Server 2 (stateless)
          └── App Server 3 (stateless)
               ↓ shared state ↓
         [Redis] + [PostgreSQL]
```

### Key Requirements

- **Stateless app servers** — no in-memory sessions
- **Shared state** — external database and cache
- **Health checks** — LB removes unhealthy instances
- **Auto-scaling** — add/remove instances based on metrics

---

## Pattern 2: Database Read Replicas

### Architecture

```
App (writes) → Primary DB
App (reads)  → Load Balancer → Replica 1
                              → Replica 2
                              → Replica 3
```

### Implementation

- Write queries → primary
- Read queries → replicas
- Accept replication lag (ms to seconds)
- Promote replica on primary failure

---

## Pattern 3: CQRS (Command Query Responsibility Segregation)

### Architecture

```
Commands (writes) → Write Model → PostgreSQL (normalized)
                                       ↓ events/CDC
Queries (reads) ← Read Model ← Elasticsearch/Redis (denormalized)
```

### When to Use

- Read and write patterns diverge significantly
- Need different optimization for reads vs writes
- High read-to-write ratio

---

## Pattern 4: Event-Driven Microservices

### Architecture

```
API Gateway → [User Service]   ← events → [Kafka]
            → [Order Service]  ← events →
            → [Payment Service]← events →
            → [Notification]   ← events →
```

### Benefits

- Services scale independently
- Loose coupling via events
- Add new consumers without changing producers

---

## Pattern 5: Cache-Aside with Read Replicas

### Architecture

```
Read Request → Check Cache (Redis)
                → HIT → Return
                → MISS → Read Replica → Store in cache → Return

Write Request → Primary DB → Invalidate cache
```

### Scaling Effect

- Cache absorbs 80-99% of reads
- Read replicas handle cache misses
- Primary DB only handles writes

---

## Pattern 6: Sharding with Proxy

### Architecture

```
App → [Shard Proxy] → Shard 1 (users 0-999K)
                    → Shard 2 (users 1M-1.99M)
                    → Shard 3 (users 2M-2.99M)
```

### Shard Proxy Responsibilities

- Route queries to correct shard
- Handle cross-shard queries (scatter-gather)
- Manage shard map and rebalancing
- Examples: Vitess (YouTube), ProxySQL

---

## Pattern 7: Async Processing with Queues

### Architecture

```
Sync Path (fast):
  Client → API → Validate → Queue task → 202 Accepted

Async Path (slow):
  Worker → Dequeue → Process → Store result → Notify client
```

### Use Cases

- Image/video processing
- Email/notification sending
- Report generation
- Data export

---

## Pattern 8: Edge Computing / CDN

### Architecture

```
User (India) → CDN Edge (Mumbai)
                → Static content? → Serve from edge cache
                → Dynamic API?    → Route to nearest origin
                → Compute needed? → Edge function (Lambda@Edge)
```

### What Runs at the Edge

- Static assets (images, CSS, JS)
- Authentication/authorization checks
- A/B test routing
- Geo-based redirects
- Request/response transformation

---

## Pattern 9: Data Pipeline Scaling

### Architecture

```
Sources → [Kafka] → [Stream Processing (Flink/Spark)] → [Data Store]
                                                          ├── Real-time: Redis/Druid
                                                          └── Batch: S3/Data Warehouse
```

### When to Use

- High-volume data ingestion (logs, events, IoT)
- Real-time analytics
- ETL pipelines

---

## Pattern 10: Multi-Region Architecture

### Architecture

```
Users → DNS (GeoDNS) → Nearest Region
                        ├── US-East
                        │   ├── LB → App Servers
                        │   ├── Primary DB
                        │   └── Redis Cache
                        ├── EU-West
                        │   ├── LB → App Servers
                        │   ├── Read Replica DB
                        │   └── Redis Cache
                        └── AP-South
                            ├── LB → App Servers
                            ├── Read Replica DB
                            └── Redis Cache
```

### Strategies

| Strategy | Consistency | Latency | Complexity |
|----------|------------|---------|------------|
| Active-Passive | Strong | High for passive region | Low |
| Active-Active (read) | Eventual for reads | Low | Medium |
| Active-Active (read/write) | Eventual | Low | High |

### Challenges

- Data replication lag
- Conflict resolution (multi-master)
- Failover orchestration
- Compliance (data residency laws)
