# Caching Cheatsheet

## Cache Strategy Decision

```
Read-heavy, tolerate stale  → Cache-Aside + TTL
Must be consistent          → Write-Through
High write throughput       → Write-Behind
Never want cold cache       → Read-Through + Cache Warming
```

## Cache Strategies Summary

| Strategy | Read | Write | Consistency |
|----------|------|-------|-------------|
| Cache-Aside | App checks cache, then DB | App writes DB, invalidates cache | Eventual |
| Read-Through | Cache fetches from DB | - | Eventual |
| Write-Through | - | Cache writes to DB sync | Strong |
| Write-Behind | - | Cache writes to DB async | Eventual |
| Write-Around | - | App writes DB directly | Eventual |

## Eviction Policies

- **LRU** — Evict least recently used (default choice)
- **LFU** — Evict least frequently used
- **TTL** — Auto-expire after set time
- **FIFO** — Evict oldest entry

## Redis vs Memcached

| | Redis | Memcached |
|-|-------|-----------|
| Types | Rich (strings, lists, sets, etc.) | Strings only |
| Persist | Yes | No |
| Cluster | Built-in | Client-side |
| Best for | Most use cases | Simple key-value caching |

## Cache Problems & Fixes

| Problem | Cause | Fix |
|---------|-------|-----|
| **Stampede** | Hot key expires | Locking, early refresh |
| **Penetration** | Non-existent keys | Cache nulls, bloom filter |
| **Avalanche** | Mass expiry | Staggered TTLs, jitter |

## Cache Key Design

```
entity:id                    → user:123
entity:id:field              → user:123:profile
entity:id:subentity          → user:123:orders
query:hash(params)           → search:abc123
```

## TTL Guidelines

| Data Type | TTL | Reason |
|-----------|-----|--------|
| User sessions | 30 min | Security |
| API responses | 1-5 min | Freshness |
| Static config | 1-24 hrs | Rarely changes |
| User profiles | 5-15 min | Balance freshness/load |
| Leaderboards | 10-60s | Near real-time |

## Interview Keywords

- "**Cache-aside** with Redis for read-heavy data"
- "**TTL** of X minutes to balance freshness and DB load"
- "**LRU eviction** when cache reaches capacity"
- "**Cache warming** on deployment to avoid cold starts"
- "**Bloom filter** to prevent cache penetration"
- "**Sorted sets** for real-time leaderboard"
