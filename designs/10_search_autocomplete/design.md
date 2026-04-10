# Design: Search Autocomplete (Typeahead)

## 1. Requirements

### Functional

- As user types, suggest top 5 search queries
- Suggestions based on popularity/frequency
- Update suggestions based on new search trends
- Support multi-language

### Non-Functional

- **Ultra-low latency**: < 100ms per keystroke
- **High availability**: 99.99%
- **Scale**: 10M queries/sec at peak
- **Relevant**: Suggestions must be useful and current

---

## 2. Estimation

```
DAU: 300M
Searches/user/day: 10
QPS: 300M × 10 / 100K = 30,000 search QPS
Chars typed per search: ~20
Autocomplete QPS: 30K × 20 = 600,000 QPS (one per keystroke)
With debouncing (50ms): ~200,000 QPS
Peak: 600,000 QPS

Unique queries to store: ~100M
Avg query length: 20 bytes
Trie storage: ~5 GB (with frequency counts)
```

---

## 3. High-Level Design

```
         ┌──────────┐
         │  Client   │ (debounce 50-100ms)
         └─────┬─────┘
               │
         ┌─────▼──────────┐
         │  API Gateway   │
         └─────┬──────────┘
               │
         ┌─────▼──────────┐        ┌────────────────┐
         │  Autocomplete  │◄───────│  Trie Cache    │
         │  Service       │        │  (in-memory)   │
         └─────┬──────────┘        └────────────────┘
               │                          ▲
         ┌─────▼──────────┐               │
         │  Search Log    │        ┌──────┴──────┐
         │  Collector     │───────▶│  Trie       │
         └────────────────┘        │  Builder    │
                                   │  (offline)  │
                                   └─────────────┘
```

---

## 4. Deep Dive

### Data Structure: Trie (Prefix Tree)

```
Root
├── 'h'
│   ├── 'e'
│   │   ├── 'l'
│   │   │   ├── 'l' → "hell" (freq: 100)
│   │   │   │   └── 'o' → "hello" (freq: 5000)
│   │   │   └── 'p' → "help" (freq: 3000)
│   │   └── 'a'
│   │       └── 'r' → "hear" (freq: 800)
│   └── 'o'
│       └── 'w' → "how" (freq: 4000)
└── ...

Query: "hel" → traverse to node → return top 5 children by frequency
  Result: ["hello" (5000), "help" (3000), ...]
```

### Optimization: Store Top K at Each Node

Instead of traversing all children, pre-compute top 5 suggestions at every node:

```
Node 'h':  top5 = ["hello", "how", "help", "hear", "hell"]
Node 'he': top5 = ["hello", "help", "hear", "hello world", "heart"]
Node 'hel': top5 = ["hello", "help", "hell", "hello world", "helmet"]
```

- **Read**: O(prefix_length) — just traverse and return stored top5
- **Space**: More memory (redundant suggestions), but reads are instant

### Trie Building (Offline)

```
Search Logs → Aggregate (MapReduce/Spark)
  → Count frequency per query per time window
  → Build Trie with top K per node
  → Serialize and push to Trie Servers

Schedule: Rebuild every 15 minutes to 1 hour
```

### Data Collection Pipeline

```
User search → Search Log (Kafka) → Aggregation Service
  → Frequency Counter (per hour / day / week)
  → Weighted Score: recent_searches × weight_recent + older × weight_old
  → Trie Builder → New Trie snapshot → Deploy to servers
```

### Trie Serving

#### Option A: In-Memory Trie on Each Server

```
Each autocomplete server loads entire Trie into memory (~5 GB)
→ O(1) lookup per prefix (array traversal)
→ Update: load new snapshot periodically
```

#### Option B: Distributed Cache (Redis)

```
Key: "prefix:hel" → Value: ["hello", "help", "hell", ...]
Key: "prefix:he"  → Value: ["hello", "help", "hear", ...]

Populate all prefix keys in Redis
→ O(1) lookup per prefix
→ Works if Trie too large for single server
```

**Recommendation**: In-memory Trie for speed, replicated across servers.

### Client-Side Optimizations

```
1. Debouncing: Wait 50-100ms after last keystroke before querying
2. Caching: Cache recent prefix results locally
3. Pre-fetch: If user typed "hel" and got results,
   pre-fetch "hell" and "helo" results
```

### Personalization

```
Combine global suggestions with personalized:
  Global: top 5 from Trie (everyone's data)
  Personal: user's recent searches matching prefix

Final: merge and rank
  Score = global_frequency × 0.7 + personal_recency × 0.3
```

### Filtering

```
Filter out:
  - Offensive/inappropriate suggestions
  - Copyrighted terms
  - Politically sensitive content

Implementation: Bloom filter or blocklist checked before returning results
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Data structure | Trie with pre-computed top K | O(1) reads, best for prefix matching |
| Storage | In-memory + replicated | Ultra-low latency requirement |
| Update frequency | Every 15-60 min | Balance freshness vs rebuild cost |
| Client optimization | Debounce + local cache | Reduce server QPS by 70% |
| Personalization | Blend global + personal | Better UX without full per-user Tries |
