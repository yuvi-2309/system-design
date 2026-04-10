# Database Cheatsheet

## SQL vs NoSQL Quick Decision

- **Need JOINs / ACID?** → SQL
- **Need flexibility / scale?** → NoSQL
- **Key-value access?** → Redis / DynamoDB
- **Document storage?** → MongoDB
- **Time-series / wide data?** → Cassandra
- **Graph relationships?** → Neo4j

## CAP Theorem

```
CP = Consistency + Partition tolerance  (reject during partition)
AP = Availability + Partition tolerance (serve stale data)
```

- **CP**: MongoDB, HBase, Redis Cluster
- **AP**: Cassandra, DynamoDB, CouchDB

## ACID

- **A**tomicity — All or nothing
- **C**onsistency — Valid state transitions
- **I**solation — Concurrent txns don't interfere
- **D**urability — Committed = permanent

## Sharding Strategies

| Strategy | Pros | Cons |
|----------|------|------|
| Hash | Even distribution | Resharding hard |
| Range | Range queries | Hotspots |
| Directory | Flexible | Lookup SPOF |

## Replication

| Type | Writes | Consistency |
|------|--------|-------------|
| Single-Leader | 1 node | Strong (sync) or eventual (async) |
| Multi-Leader | Multiple | Conflict resolution needed |
| Leaderless | Any node | Quorum: W + R > N |

## Quorum Formula

```
N = total replicas
W = write quorum
R = read quorum
W + R > N  → strong consistency
```

Example: N=3, W=2, R=2 → always read latest write

## Index Types

- **B-Tree** — Range queries, sorted (default)
- **Hash** — Exact match only
- **Composite** — Multi-column
- **Full-text** — Search (inverted index)

## Scaling Cheat Sheet

```
Read-heavy  → Read replicas + caching
Write-heavy → Sharding + async writes
Both        → Sharding + replicas + CQRS
```

## Key Numbers

| Metric | PostgreSQL | MongoDB | Cassandra | Redis |
|--------|-----------|---------|-----------|-------|
| Read latency | 1-5 ms | 1-5 ms | 1-5 ms | < 1 ms |
| Write latency | 1-5 ms | 1-5 ms | 1-5 ms | < 1 ms |
| Scale | Vertical + replicas | Sharding | Horizontal | In-memory |
| Max data | TBs | TBs | PBs | ~100 GB |

## Interview Keywords

- "We'll use **PostgreSQL** for ACID-compliant transactional data"
- "**DynamoDB** for high-throughput, low-latency key-value access"
- "**Cassandra** for write-heavy, time-series data"
- "**Read replicas** to scale reads, **sharding** to scale writes"
- "**B-tree index** on frequently queried columns"
- "**CDC with Debezium** to sync DB changes to search/cache"
