# Estimation Templates

Ready-to-use templates for back-of-envelope calculations in system design interviews.

---

## Quick Reference Constants

### Time

```
1 day   = 86,400s  ≈ 10^5 (100K)
1 month = 2.5 × 10^6
1 year  = 3 × 10^7
```

### Data

```
1 KB = 10^3 bytes
1 MB = 10^6 bytes
1 GB = 10^9 bytes
1 TB = 10^12 bytes
1 PB = 10^15 bytes
```

### Server Capacity (per machine)

```
Web server:  10K-50K req/s
App server:  ~1K req/s (with business logic)
PostgreSQL:  ~5K simple queries/s
MySQL:       ~5K simple queries/s
Redis:       ~100K ops/s
Kafka:       ~100K-500K msg/s
```

---

## Template 1: URL Shortener

```
GIVEN:
  New URLs per day:    100 million
  URL redirects/day:   1 billion (10:1 read:write)
  URL record size:     500 bytes (short_url + long_url + metadata)
  Retention:           5 years

QPS:
  Write QPS = 100M / 100K = 1,000 QPS
  Read QPS  = 1B / 100K  = 10,000 QPS
  Peak Read = 10K × 3    = 30,000 QPS

STORAGE:
  Daily   = 100M × 500 B = 50 GB/day
  5-year  = 50 GB × 1825 = ~91 TB
  With 3× replication     = ~273 TB

CACHE:
  Hot URLs (20%) = 1B redirects, 20% unique = 200M × 500B = 100 GB
  Redis nodes = 100 GB / 25 GB = 4 nodes

BANDWIDTH:
  Read = 10K QPS × 500 B = 5 MB/s
```

---

## Template 2: Twitter / Social Feed

```
GIVEN:
  DAU:                 300 million
  Avg tweets/user/day: 2
  Avg reads/user/day:  100 (feed loads)
  Tweet size:          250 bytes (text) + optional media

QPS:
  Write QPS = 300M × 2 / 100K  = 6,000 QPS
  Read QPS  = 300M × 100 / 100K = 300,000 QPS
  Peak Read = 300K × 3          = 900,000 QPS

STORAGE (text only):
  Tweets/day = 600M
  Daily   = 600M × 250 B = 150 GB/day
  5-year  = 150 GB × 1825 = ~274 TB

STORAGE (with media, 10% have images):
  Media/day = 60M × 1 MB = 60 TB/day
  5-year media = 60 TB × 1825 = ~109 PB

CACHE:
  Hot tweets (20%) = 600M × 0.2 × 250B = 30 GB → fits in Redis

SERVERS:
  App servers = 900K peak / 1K per server = 900 servers
```

---

## Template 3: Chat System (WhatsApp)

```
GIVEN:
  DAU:                  500 million
  Avg messages/user/day: 50
  Message size:          200 bytes
  Group size avg:        10

QPS:
  Write QPS = 500M × 50 / 100K = 250,000 QPS
  Peak      = 250K × 3         = 750,000 QPS

STORAGE:
  Messages/day = 25 billion
  Daily     = 25B × 200 B = 5 TB/day
  Yearly    = 5 TB × 365  = 1.8 PB/year
  5-year    = 9 PB

BANDWIDTH:
  = 250K QPS × 200 B = 50 MB/s

WEBSOCKET CONNECTIONS:
  = 500M concurrent connections (at peak)
  At ~50K connections per server = 10,000 WebSocket servers
```

---

## Template 4: YouTube / Video Streaming

```
GIVEN:
  DAU:                    800 million
  Videos watched/user/day: 5
  New videos/day:          500,000
  Avg video length:        5 min
  Avg video size (HD):     300 MB (after transcoding)
  Stream bitrate (avg):    5 Mbps

QPS:
  Video views = 800M × 5 / 100K     = 40,000 QPS
  Upload QPS  = 500K / 100K          = 5 QPS
  Search QPS  = 800M × 3 / 100K      = 24,000 QPS

STORAGE:
  Daily uploads = 500K × 300 MB = 150 TB/day (just one format)
  Multiple formats (4 resolutions) = 600 TB/day
  Yearly = 600 TB × 365 = ~219 PB/year

BANDWIDTH:
  Concurrent viewers (5% of DAU) = 40M
  Stream bandwidth = 40M × 5 Mbps = 200 Tbps → CDN handles this

CDN:
  Daily data served = 4B views × 300 MB × (avg watch 50%) = 600 PB/day
```

---

## Template 5: Instagram / Photo Sharing

```
GIVEN:
  DAU:                   500 million
  Photos uploaded/day:    100 million
  Avg photo size:         1.5 MB (original), 200 KB (compressed)
  Photos viewed/user/day: 30

QPS:
  Upload QPS = 100M / 100K     = 1,000 QPS
  View QPS   = 500M × 30 / 100K = 150,000 QPS
  Peak View  = 150K × 3        = 450,000 QPS

STORAGE:
  Daily (original)    = 100M × 1.5 MB = 150 TB/day
  Daily (compressed)  = 100M × 200 KB = 20 TB/day
  Daily (thumbnails)  = 100M × 20 KB  = 2 TB/day
  Total daily ≈ 172 TB/day
  5-year = 172 TB × 1825 = ~314 PB

CACHE:
  Hot photos (20%) = 100M × 0.2 × 200 KB = 4 TB → distributed Redis
```

---

## Template 6: E-Commerce (Amazon)

```
GIVEN:
  DAU:                   100 million
  Products:              500 million
  Orders per day:        10 million
  Avg product page size: 5 KB (data) + images
  Avg order size:        2 KB

QPS:
  Product search/browse = 100M × 20 / 100K = 20,000 QPS
  Order QPS = 10M / 100K                   = 100 QPS
  Peak browse = 60,000 QPS
  Peak order (flash sale) = 1,000 QPS

STORAGE:
  Product catalog = 500M × 5 KB = 2.5 TB
  Daily orders = 10M × 2 KB = 20 GB/day
  5-year orders = 20 GB × 1825 = 36.5 TB

CACHE:
  Hot products (20%) = 100M × 5 KB = 500 GB
```

---

## Template 7: Rate Limiter

```
GIVEN:
  Users:                50 million
  Requests/user/min:    10 (limit)
  Total expected QPS:   200,000

Per-user counter:
  Storage per counter = 20 bytes (user_id + count + timestamp)
  Total active users in window = 5M (10% online)
  Memory = 5M × 20 B = 100 MB → easily fits in Redis

Redis ops/sec:
  Each request = 1 GET + 1 INCR = 2 ops
  200K QPS × 2 = 400K Redis ops/s → fits in 4-5 Redis nodes
```

---

## Template 8: Notification System

```
GIVEN:
  Users:                  500 million
  Notifications/user/day: 5 (push, email, SMS)
  Push notification size: 500 bytes
  Email size:             5 KB

QPS:
  Total notifications = 500M × 5 / 100K = 25,000/s
  Peak = 75,000/s

BANDWIDTH:
  Push: 25K × 500 B = 12.5 MB/s
  Email: (assume 30% email) = 8K × 5 KB = 40 MB/s

QUEUE DEPTH:
  If processing takes 10ms each
  Workers needed = 25K × 10ms = 250 concurrent workers
```

---

## Estimation Shortcut Table

| Scale | DAU | QPS (10 actions/user) | Storage/day (1KB/action) |
|-------|-----|----------------------|-------------------------|
| Small | 100K | 10 | 1 GB |
| Medium | 10M | 1,000 | 100 GB |
| Large | 100M | 10,000 | 1 TB |
| Huge | 1B | 100,000 | 10 TB |
