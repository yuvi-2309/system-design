# Design: Search Engine (Google)

## 1. Requirements

### Functional

- Crawl the web and index pages
- Accept keyword queries → return ranked results
- Autocomplete and spelling correction
- Support billions of pages
- Fresh results (re-crawl and re-index regularly)

### Non-Functional

- **Low latency**: Results in < 500ms
- **Scale**: 100B+ web pages indexed, 8.5B searches/day
- **Relevance**: Best results ranked first
- **Freshness**: News/trending content indexed within minutes
- **Availability**: 99.99%

---

## 2. Estimation

```
Web pages: 100 billion
Avg page size (text after stripping HTML): 50 KB
Raw storage: 100B × 50 KB = 5 PB (compressed → ~1 PB)
Search QPS: 8.5B / 86400 = 100,000 QPS
Index size: inverted index ≈ 500 TB (compressed)
Crawl rate: 1B pages/day → 11,500 pages/sec
```

---

## 3. High-Level Design

```
  ┌──────────┐
  │ Internet │
  └─────┬────┘
        │
  ┌─────▼──────┐    ┌──────────────┐
  │  Crawler   │───▶│ URL Frontier │
  └─────┬──────┘    └──────────────┘
        │
  ┌─────▼──────┐
  │ Document   │
  │ Processor  │
  └─────┬──────┘
        │
  ┌─────▼──────┐
  │  Indexer   │
  └─────┬──────┘
        │
  ┌─────▼──────────┐
  │ Inverted Index │
  └─────────┬──────┘
            │
  ┌─────────▼──────┐
  │ Query Service  │ ◀── Users
  └────────────────┘
```

---

## 4. Deep Dive

### Web Crawling

```
URL Frontier:
  Priority queue of URLs to crawl
  Politeness: one request per domain at a time
  Freshness priority: news sites > static pages

Crawl flow:
  1. Dequeue URL from frontier
  2. Check robots.txt (cached per domain)
  3. Fetch page (HTTP GET with timeout)
  4. Parse HTML → extract text + outbound links
  5. Dedup: content hash (SimHash) to detect near-duplicates
  6. Add new URLs to frontier (if not seen before, Bloom filter)
  7. Send document to processing pipeline
```

### Document Processing

```
1. HTML parsing → extract text, title, headings, metadata
2. Language detection
3. Tokenization → split text into terms
4. Normalization:
   - Lowercase
   - Stemming: "running" → "run"
   - Stop word removal: "the", "is", "at"
5. Extract features:
   - Term frequency (TF) per document
   - Document metadata (title, URL, date, language)
   - Link structure (inbound/outbound links)
```

### Inverted Index

```
Forward index: document → [terms]
  doc_1 → ["distributed", "systems", "design"]

Inverted index: term → [documents]   ← this is the key structure
  "distributed" → [(doc_1, tf=3, pos=[1,15,42]), (doc_5, tf=1, pos=[8])]
  "systems"     → [(doc_1, tf=2, pos=[2,20]), (doc_3, tf=5, pos=[1,3,7,12,30])]

Posting list: sorted list of (doc_id, term_frequency, positions)

Storage: Sharded by term (or term range)
  Shard A: terms a-f
  Shard B: terms g-m
  ...

Compression:
  Doc IDs stored as deltas: [1, 5, 12, 100] → [1, 4, 7, 88]
  Variable-byte encoding: small deltas = fewer bytes
```

### Query Processing

```
Query: "distributed system design"

1. Tokenize + normalize: ["distribut", "system", "design"]
2. Look up each term in inverted index:
   "distribut" → [doc1, doc5, doc8, doc15, ...]
   "system"    → [doc1, doc3, doc5, doc12, ...]
   "design"    → [doc1, doc5, doc7, doc20, ...]
3. Intersect posting lists: doc1, doc5 match all terms
4. Score each candidate document
5. Return top K results
```

### Ranking (PageRank + BM25)

```
BM25 (text relevance):
  Score how well document matches query terms
  Considers: term frequency, document length, inverse document frequency
  
  BM25(D, Q) = Σ IDF(q) × (tf × (k1+1)) / (tf + k1 × (1 - b + b × |D|/avgdl))

PageRank (link authority):
  Each page has a score based on inbound links
  Links from high-PageRank pages count more
  
  PR(A) = (1-d)/N + d × Σ PR(T) / L(T)
  (d = damping factor = 0.85, L(T) = outbound links from T)

Final ranking:
  Combined score = w1 × BM25 + w2 × PageRank 
                 + w3 × freshness + w4 × user_signals
                 + w5 × domain_authority
```

### Index Serving Architecture

```
Index sharding:
  Option A: By document (each shard holds full index for subset of docs)
  Option B: By term (each shard holds posting lists for subset of terms)
  
  Production: By document (easier to balance, parallel scoring)

Query flow:
  1. Query hits front-end → spell check, query expansion
  2. Scatter to all index shards in parallel
  3. Each shard returns top K candidates with scores
  4. Gather and merge results
  5. Re-rank top results (ML model)
  6. Return final top 10

Caching:
  Popular queries cached: "weather" → cached result (TTL 5 min)
  Query cache hit rate: ~30-40%
```

### Freshness

```
Crawl priority tiers:
  Tier 1 (minutes): News sites, social media
  Tier 2 (hours): Forums, blogs, dynamic sites
  Tier 3 (days): Static content, corporate sites
  Tier 4 (weeks): Rarely changing pages

Real-time indexing pipeline:
  Crawl → Kafka → Stream processor → Update index shard
  For breaking news: bypass batch pipeline, direct index update
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Index structure | Inverted index | Standard for full-text search |
| Sharding | By document | Parallel scoring, easier balancing |
| Ranking | BM25 + PageRank + ML | Multi-signal relevance |
| Freshness | Tiered crawl + streaming | Balance freshness and resources |
| Compression | Delta + variable-byte | Reduce index size 5-10× |
| Serving | Scatter-gather | Parallel search across shards |
