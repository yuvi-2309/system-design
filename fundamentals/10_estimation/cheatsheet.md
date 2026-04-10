# Estimation Cheatsheet

## Quick Constants

```
Seconds/day ≈ 100,000 (10^5)
Seconds/month ≈ 2,500,000 (2.5 × 10^6)
Seconds/year ≈ 30,000,000 (3 × 10^7)
```

## QPS Formula

```
QPS = DAU × actions_per_user / 100,000
Peak = QPS × 3
```

## Storage Formula

```
Daily = writes/day × avg_size
Yearly = daily × 365
5-Year = daily × 1,825
With replication = total × 3
```

## Cache Formula (80/20)

```
Cache = total_items × 0.2 × avg_size
Redis nodes = cache_size / 25 GB
```

## Bandwidth Formula

```
Bandwidth = QPS × avg_response_size
```

## Server Formula

```
Servers = Peak_QPS / 1,000 (app server)
Add 30% headroom
```

## Common Data Sizes

| Type | Size |
|------|------|
| Text message | 200-500 B |
| User profile | 1-5 KB |
| Thumbnail | 10-50 KB |
| Image | 200 KB - 2 MB |
| 1 min video (HD) | 50-100 MB |

## Server Capacities

| Type | Throughput |
|------|-----------|
| Web server | 10K-50K req/s |
| App server | 500-2K req/s |
| PostgreSQL | 5K-10K q/s |
| Redis | 100K ops/s |
| Kafka | 100K-500K msg/s |

## Availability

| Nines | Downtime/Year |
|-------|---------------|
| 99% | 3.65 days |
| 99.9% | 8.77 hours |
| 99.99% | 52.6 minutes |
| 99.999% | 5.26 minutes |

## Estimation Checklist

1. ✅ Clarify DAU / scale
2. ✅ Calculate QPS (read + write)
3. ✅ Peak QPS (×3)
4. ✅ Storage (daily → yearly → 5-year)
5. ✅ Bandwidth
6. ✅ Servers
7. ✅ Cache
8. ✅ Don't forget: replication, peak, compression

## Common Mistakes

- Forgetting peak multiplier (2-3×)
- Not accounting for replication (×3)
- Ignoring read:write ratio
- Spending too long (keep to 3-5 min)
