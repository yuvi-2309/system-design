# Scaling Cheatsheet

## Vertical vs Horizontal

| | Vertical (Scale Up) | Horizontal (Scale Out) |
|-|---------------------|----------------------|
| How | Bigger machine | More machines |
| Limit | Hardware max | Virtually unlimited |
| Complexity | Low | High (distributed) |
| Downtime | Usually yes | Rolling updates |
| Cost | Expensive at scale | Cost-effective |

## Scaling Roadmap

```
Stage 1: Single server → Vertical scaling
Stage 2: Separate DB → DB on its own server
Stage 3: Cache layer → Redis for hot data
Stage 4: Load balancer → Multiple app servers
Stage 5: Read replicas → Scale DB reads
Stage 6: CDN → Offload static assets
Stage 7: Sharding → Scale DB writes
Stage 8: Microservices → Independent scaling
Stage 9: Multi-region → Global presence
```

## Stateless Checklist

- ❌ No in-memory sessions → use Redis
- ❌ No local file storage → use S3
- ❌ No server-specific config → use env vars
- ✅ JWT/token-based auth
- ✅ External cache (Redis)
- ✅ External database

## Database Scaling Path

```
Vertical → Read Replicas → Caching → Sharding → CQRS
```

## Auto-Scaling Metrics

| Metric | Scale Out | Scale In |
|--------|-----------|----------|
| CPU | > 70% | < 30% |
| Memory | > 80% | < 40% |
| Request count | > threshold | < threshold |
| Queue depth | Growing | Empty |

## Bottleneck → Solution

| Bottleneck | Solution |
|-----------|----------|
| Slow reads | Cache + read replicas |
| Slow writes | Sharding + async queues |
| Single server | Load balancer + horizontal |
| API latency | CDN + edge computing |
| Hot partition | Better shard key + cache |

## Server Capacity (Rough)

| Component | Capacity |
|-----------|----------|
| Nginx | 10K-50K connections |
| App server | 500-2K req/s |
| PostgreSQL | 5K-10K queries/s |
| Redis | 100K ops/s |
| Kafka | 100K-500K msg/s |

## Interview Keywords

- "**Horizontal scaling** with stateless app servers"
- "**Auto-scaling group** behind load balancer"
- "**Read replicas** for read-heavy workloads"
- "**Sharding** by user_id for write scaling"
- "**Async processing** via message queue for slow operations"
- "**CDN** for static content delivery"
- "**CQRS** to separate read and write models"
