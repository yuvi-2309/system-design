# Design: Web Crawler

## 1. Requirements

### Functional

- Crawl billions of web pages
- Store page content for indexing
- Handle politeness (respect robots.txt)
- Detect and avoid duplicate content
- Handle dynamic content (JavaScript-rendered pages)

### Non-Functional

- **Scalability**: Crawl 1 billion pages per week
- **Robustness**: Handle malformed HTML, timeouts, traps
- **Politeness**: Don't overwhelm any single website
- **Extensible**: Easy to add new content types

---

## 2. Estimation

```
Pages to crawl: 1 billion/week
Pages/second: 1B / (7 × 86400) ≈ 1,650 pages/sec
Peak: ~5,000 pages/sec

Avg page size: 500 KB (HTML + assets)
Daily storage: 1B/7 × 500 KB ≈ 70 TB/day
Monthly: ~2.1 PB

Metadata per URL: ~500 bytes
URL frontier: 10B URLs × 500B = 5 TB
```

---

## 3. High-Level Design

```
┌─────────────┐     ┌───────────┐     ┌─────────────┐
│  Seed URLs   │────▶│   URL     │────▶│   URL       │
│              │     │  Frontier  │     │  Fetcher    │
└─────────────┘     └─────┬──────┘     └──────┬──────┘
                          ▲                    │
                          │              ┌─────▼──────┐
                    ┌─────┴──────┐       │   DNS      │
                    │  URL       │       │  Resolver  │
                    │  Filter    │       └─────┬──────┘
                    └─────┬──────┘             │
                          ▲              ┌─────▼──────┐
                    ┌─────┴──────┐       │  Content   │
                    │  URL       │       │  Parser    │
                    │  Extractor │       └─────┬──────┘
                    └─────┬──────┘             │
                          ▲              ┌─────▼──────┐
                          │              │  Dedup     │
                          └──────────────│  Checker   │
                                         └─────┬──────┘
                                               │
                                         ┌─────▼──────┐
                                         │  Content   │
                                         │  Store     │
                                         └────────────┘
```

---

## 4. Deep Dive

### URL Frontier (Priority Queue)

The URL frontier determines **what to crawl next**.

```
┌────────────────────────────────────────┐
│              URL Frontier              │
│                                        │
│  ┌──────────────┐  ┌───────────────┐   │
│  │  Prioritizer │  │  Politeness   │   │
│  │              │  │  Controller   │   │
│  │  High: [...]  │  │              │   │
│  │  Med:  [...]  │  │ host1: [...] │   │
│  │  Low:  [...]  │  │ host2: [...] │   │
│  └──────────────┘  │ host3: [...] │   │
│                     └───────────────┘   │
└────────────────────────────────────────┘
```

#### Priority

- PageRank or domain authority
- Freshness (recrawl frequently updated pages)
- Page depth (closer to root = higher priority)

#### Politeness

- **Per-host rate limiting**: Max 1 request per second per domain
- Respect `robots.txt`: Parse and cache per domain
- Respect `Crawl-delay` directive
- Queue per host → single thread per host

### URL Fetcher

```
URL → DNS Resolution → HTTP Request → Response

Optimizations:
  - DNS caching (avoid repeated lookups)
  - Connection pooling (reuse TCP connections)
  - Distributed across many machines
  - Timeout handling (max 30s per page)
  - Retry with backoff (max 3 retries)
```

### Content Parser & Extractor

```
HTML Response → Parser
  ├── Extract text content → Content Store
  ├── Extract links → URL Extractor
  ├── Extract metadata (title, description)
  └── Detect content type (HTML, PDF, image)
```

### Deduplication

#### URL Dedup

```
Before adding to frontier:
  1. Normalize URL (remove fragments, sort query params, lowercase)
     https://Example.com/path?b=2&a=1#section 
     → https://example.com/path?a=1&b=2
  
  2. Check Bloom filter (memory-efficient)
     → Probably seen? → Check exact store
     → Definitely not seen? → Add to frontier
```

#### Content Dedup

```
For each fetched page:
  1. Compute content fingerprint: SimHash or MinHash
  2. Check fingerprint store
  3. If similar content exists → skip (don't store duplicate)
```

**SimHash**: Locality-sensitive hash. Similar content → similar hashes.

```
hamming_distance(simhash(page_a), simhash(page_b)) < threshold → duplicate
```

### Handling Traps

| Trap | Description | Solution |
|------|-------------|----------|
| Infinite loops | URL patterns generating infinite pages | Max depth limit per domain |
| Spider traps | Dynamic URLs with infinite parameters | URL pattern detection |
| Large pages | Extremely large HTML | Max page size (10 MB) |
| Slow servers | Servers that respond very slowly | Timeout (30s) |
| Rate limits | 429 responses | Back off, respect Retry-After |

### Robots.txt

```
# Example robots.txt
User-agent: *
Disallow: /private/
Disallow: /admin/
Crawl-delay: 2

User-agent: MyBot
Allow: /
Disallow: /private/
```

- Fetch and cache robots.txt per domain
- TTL: 24 hours
- Respect all directives

---

## 5. Storage

### URL Store

```
Visited URLs: Bloom filter (memory-efficient) + persistent store
  10 billion URLs: Bloom filter ≈ 10 GB RAM (0.1% false positive)
```

### Content Store

```
Crawled pages → S3 / HDFS
  Key: URL hash
  Value: compressed HTML + metadata
  
Index: URL → storage location (for retrieval)
```

### Metadata Store

```
url_metadata:
  url_hash: BIGINT (PK)
  url: TEXT
  last_crawled: TIMESTAMP
  status_code: INT
  content_hash: BIGINT
  priority: INT
```

---

## 6. Scaling

```
Workers: 1,650 pages/sec
  At 1 page/sec per thread × 10 threads/machine = 10 pages/sec/machine
  Machines needed: 1,650 / 10 = 165 machines

Distribute by domain:
  hash(domain) → worker group
  Each worker group handles specific domains
  → Ensures politeness (single crawler per domain)
```

---

## 7. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| URL dedup | Bloom filter + DB | Memory efficient, acceptable false positives |
| Content dedup | SimHash | Detects near-duplicates, not just exact |
| Storage | S3/HDFS | Cheap, scalable for petabytes |
| Politeness | Per-host queue + rate limit | Don't get blocked |
| Priority | PageRank-based | Crawl important pages first |
| URL frontier | Distributed priority queue | Scale crawl rate |
