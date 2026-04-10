# Estimation Patterns

## Pattern 1: QPS Estimation Framework

### Steps

```
1. Get DAU (Daily Active Users)
2. Estimate actions per user per day
3. QPS = DAU × actions / 86,400 (round to 100K)
4. Peak QPS = avg QPS × 2-3
```

### Quick Reference

| DAU | Actions/User/Day | QPS | Peak QPS |
|-----|-------------------|-----|----------|
| 1M | 10 | 100 | 300 |
| 10M | 10 | 1,000 | 3,000 |
| 100M | 10 | 10,000 | 30,000 |
| 100M | 100 | 100,000 | 300,000 |
| 1B | 10 | 100,000 | 300,000 |

---

## Pattern 2: Storage Estimation Framework

### Steps

```
1. Daily new data = writes_per_day × avg_size
2. Add replication factor (×3)
3. Project forward (×365 for 1 year, ×1825 for 5 years)
4. Add 30% for metadata/overhead
```

### Quick Reference

| Daily Data | 1 Year | 5 Years |
|-----------|--------|---------|
| 1 GB/day | 365 GB | 1.8 TB |
| 10 GB/day | 3.65 TB | 18 TB |
| 100 GB/day | 36.5 TB | 182 TB |
| 1 TB/day | 365 TB | 1.8 PB |
| 100 TB/day | 36.5 PB | 182 PB |

---

## Pattern 3: Cache Sizing (80/20 Rule)

### Steps

```
1. Total data = N items × avg_size
2. Hot data = 20% of total
3. Cache = hot data size
4. Redis nodes = cache_size / 25 GB (safe per-node limit)
```

### Example

```
500M user profiles × 1 KB each = 500 GB total
Hot (20%) = 100 GB
Redis nodes = 100 GB / 25 GB = 4 nodes (+ replicas = 8)
```

---

## Pattern 4: Bandwidth Estimation

### Steps

```
1. Incoming = write_QPS × avg_request_size
2. Outgoing = read_QPS × avg_response_size
3. Total = incoming + outgoing
```

### Quick Reference

| QPS | Avg Size | Bandwidth |
|-----|----------|-----------|
| 1,000 | 1 KB | 1 MB/s |
| 10,000 | 1 KB | 10 MB/s |
| 100,000 | 1 KB | 100 MB/s |
| 10,000 | 1 MB | 10 GB/s |

---

## Pattern 5: Server Estimation

### Steps

```
1. Get peak QPS
2. Divide by server capacity (typically 1000 req/s for app server)
3. Add 30% headroom
4. Consider different types (web, app, DB, cache)
```

### Quick Reference

| Peak QPS | App Servers (1K/s) | With Headroom |
|----------|-------------------|---------------|
| 1,000 | 1 | 2 |
| 10,000 | 10 | 13 |
| 100,000 | 100 | 130 |
| 1,000,000 | 1,000 | 1,300 |

---

## Pattern 6: Database Estimation

### Read-Heavy (10:1 read:write)

```
Total QPS = 100K
Read QPS = 90K → need read replicas
Write QPS = 10K → single primary may suffice

Read replicas needed = 90K / 10K per replica = 9 replicas
```

### Write-Heavy (needs sharding)

```
Write QPS = 50K
Single DB = 5K writes/s

Shards needed = 50K / 5K = 10 shards
```

---

## Pattern 7: Network Estimation

### Data Center Costs

```
1 Gbps = 125 MB/s ≈ $0.01-0.05/GB (cloud egress)
10 Gbps = 1.25 GB/s
100 Gbps = 12.5 GB/s
```

### Cross-Region Data Transfer

```
Daily data sync = 100 GB
Monthly cost ≈ 100 GB × 30 days × $0.02/GB = $60/month
```

---

## Pattern 8: Availability Estimation

### Serial Components

```
Availability = A1 × A2 × A3
If each = 99.9% → 0.999³ = 99.7%
```

### Parallel (Redundant) Components

```
Availability = 1 - (1-A)^n
With 2 replicas at 99.9% → 1 - (0.001)² = 99.9999%
```

### System-Wide

```
Web server (99.99%) × App server (99.99%) × DB (99.99%)
= 0.9999³ = 99.97%

Add redundancy: each component has 2 instances
DB: 1 - (1-0.9999)² = 99.999999%
Better overall availability
```

---

## Pattern 9: Capacity Planning Growth

### Steps

```
1. Current load
2. Expected growth rate (20-50% YoY typical)
3. Plan for 3-5 years
4. Leave 30% headroom
```

### Growth Projection

```
Current DAU: 10M
Growth rate: 30% YoY

Year 0: 10M
Year 1: 13M
Year 2: 17M
Year 3: 22M
Year 5: 37M

Design for Year 3 load with headroom = ~30M DAU
```

---

## Pattern 10: Cost Estimation (Cloud)

### Rough Cloud Costs

| Resource | Cost (approx) |
|----------|------|
| Compute (m5.xlarge) | $0.20/hr = ~$145/month |
| Redis (r6g.large) | $0.15/hr = ~$108/month |
| RDS PostgreSQL (db.r5.xlarge) | $0.50/hr = ~$360/month |
| S3 storage | $0.023/GB/month |
| S3 requests | $0.0004/1000 GET |
| Data transfer (egress) | $0.09/GB |
| CloudFront (CDN) | $0.085/GB |

### Example: 10M DAU App (Monthly)

```
App servers (20 × m5.xlarge):    20 × $145 = $2,900
Redis (3 nodes):                 3 × $108 = $324
PostgreSQL (primary + replica):  2 × $360 = $720
S3 (10 TB):                      10,000 × $0.023 = $230
Data transfer (50 TB egress):   50,000 × $0.09 = $4,500
CDN:                             varies

Rough total: ~$9,000/month
```
