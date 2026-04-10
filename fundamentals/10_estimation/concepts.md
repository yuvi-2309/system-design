# Estimation Concepts

## 1. Why Back-of-Envelope Estimation?

System design interviews test your ability to:

- Estimate scale (users, data, traffic)
- Size infrastructure (servers, storage, bandwidth)
- Identify bottlenecks early
- Make informed trade-offs

---

## 2. Key Numbers to Memorize

### Powers of Two

| Power | Value | Approx | Unit |
|-------|-------|--------|------|
| 2^10 | 1,024 | ~1 thousand | 1 KB |
| 2^20 | 1,048,576 | ~1 million | 1 MB |
| 2^30 | 1,073,741,824 | ~1 billion | 1 GB |
| 2^40 | | ~1 trillion | 1 TB |
| 2^50 | | ~1 quadrillion | 1 PB |

### Time Conversions

| Period | Seconds |
|--------|---------|
| 1 minute | 60 |
| 1 hour | 3,600 |
| 1 day | 86,400 (~100K) |
| 1 month | 2,592,000 (~2.5M) |
| 1 year | 31,536,000 (~30M) |

**Quick trick**: ~100K seconds/day, ~2.5M seconds/month

### Latency Numbers

| Operation | Latency |
|-----------|---------|
| L1 cache | 0.5 ns |
| L2 cache | 7 ns |
| RAM | 100 ns |
| SSD random read | 150 µs |
| HDD random read | 10 ms |
| Same datacenter round trip | 500 µs |
| Cross-continent round trip | 150 ms |

---

## 3. QPS (Queries Per Second) Estimation

### Formula

```
QPS = DAU × queries_per_user / seconds_per_day

DAU = Daily Active Users
seconds_per_day ≈ 100,000 (use 100K for easy math)
```

### Example: Twitter

```
DAU: 300 million
Avg tweets viewed per user per day: 100
Peak multiplier: 2-3x

Read QPS  = 300M × 100 / 100K = 300,000 QPS
Peak QPS  = 300K × 3 = 900,000 QPS

Tweets per day: ~500 million
Write QPS = 500M / 100K = 5,000 QPS
```

---

## 4. Storage Estimation

### Formula

```
Daily storage = daily_new_records × avg_record_size
Annual storage = daily_storage × 365
```

### Common Data Sizes

| Data Type | Size |
|-----------|------|
| Short string (name, email) | 100-200 bytes |
| Tweet / short message | 250-500 bytes |
| User profile (text fields) | 1-5 KB |
| Thumbnail image | 10-50 KB |
| Regular image | 200 KB - 2 MB |
| High-res photo | 2-10 MB |
| 1 min SD video | 5-10 MB |
| 1 min HD video | 50-100 MB |
| 1 min 4K video | 200-400 MB |

### Example: Instagram

```
Photos per day: 100 million
Avg photo size: 1 MB (after compression)

Daily storage  = 100M × 1 MB = 100 TB/day
Annual storage = 100 TB × 365 = ~36.5 PB/year
```

---

## 5. Bandwidth Estimation

### Formula

```
Bandwidth = QPS × avg_response_size
```

### Example: Video Streaming (YouTube)

```
Concurrent viewers: 5 million
Avg stream bitrate: 5 Mbps

Bandwidth = 5M × 5 Mbps = 25 Tbps (terabits per second)
```

---

## 6. Server Estimation

### Typical Server Capacity (Rough)

| Metric | Capacity |
|--------|----------|
| Web server (static) | 10K-50K req/s |
| App server (API logic) | 500-2,000 req/s |
| Database server (simple queries) | 5K-10K queries/s |
| Database server (complex queries) | 100-500 queries/s |
| Redis | 100K ops/s |
| Kafka broker | 100K-500K msg/s |

### Formula

```
Servers needed = Peak QPS / capacity_per_server

Example:
Peak QPS = 300,000
App server capacity = 1,000 req/s
Servers needed = 300,000 / 1,000 = 300 servers
```

---

## 7. Memory Estimation

### Formula

```
Cache size = number_of_hot_items × avg_item_size
```

### 80/20 Rule (Pareto Principle)

20% of data generates 80% of traffic. Cache the hot 20%.

```
Example: URL Shortener
Total URLs: 500 million
Hot URLs (20%): 100 million
Avg URL mapping size: 500 bytes

Cache = 100M × 500 bytes = 50 GB → fits in a few Redis nodes
```

---

## 8. Estimation Templates

### Template: Social Media App

```
Given:
  MAU = 500 million
  DAU = 200 million
  Avg posts per user per day = 2

QPS:
  Post writes = 200M × 2 / 100K = 4,000 QPS
  Post reads (assuming 50 reads per user) = 200M × 50 / 100K = 100,000 QPS
  Peak = 3× = 300,000 read QPS

Storage (5 years):
  Posts per day = 400 million
  Size per post = 500 bytes (text) + 1 MB (optional media)
  Text storage per day = 400M × 500 bytes = 200 GB/day
  Media storage per day = 100M (25% have media) × 1 MB = 100 TB/day
  5-year text = 200 GB × 365 × 5 = 365 TB
  5-year media = 100 TB × 365 × 5 = ~182 PB

Bandwidth:
  Read bandwidth = 100K QPS × 1 KB avg response = 100 MB/s (text)
  Media bandwidth = need CDN

Servers:
  App servers = 300K peak QPS / 1K per server = 300 servers
  DB servers = depends on sharding strategy

Cache:
  Hot posts (20%) = 400M × 0.2 × 500 bytes = 40 GB → few Redis nodes
```

---

## 9. Common Estimation Gotchas

| Gotcha | Correction |
|--------|-----------|
| Forgetting peak traffic | Peak = 2-5× average |
| Ignoring replication | Storage × replication factor (usually 3) |
| Forgetting metadata | DB rows have overhead (indexes, headers) |
| Single-region thinking | Multi-region = 2-3× resources |
| Ignoring compression | Can reduce storage 30-70% |
| Forgetting backups | Add 30-100% storage for backups |
| Read-to-write ratio | Most apps are 10:1 to 100:1 read-heavy |

---

## 10. Step-by-Step Estimation Process

### During the Interview

```
Step 1: Clarify scale
  "How many users? Daily active users?"
  "How many X per user per day?"

Step 2: Calculate QPS
  Reads: DAU × reads_per_user / 100K
  Writes: DAU × writes_per_user / 100K
  Peak: 2-3× average

Step 3: Calculate storage
  Daily new data = writes_per_day × avg_size
  5-year projection = daily × 365 × 5

Step 4: Calculate bandwidth
  QPS × avg_response_size

Step 5: Calculate server/cache needs
  Servers = peak_QPS / server_capacity
  Cache = hot_data_size (20% × total)
```

### Rounding Rules

- Round to nearest order of magnitude
- Use 10^n notation freely
- 86,400 ≈ 100,000 (10^5)
- 2.5M ≈ 3M seconds/month
- Don't spend more than 3-5 minutes on estimation
