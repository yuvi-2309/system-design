# Storage Patterns

## Pattern 1: Pre-Signed URL Upload

### Problem

Uploading files through your app server creates a bottleneck.

### Solution

```
1. Client → App Server: "I want to upload user_avatar.jpg"
2. App Server → S3: Generate pre-signed PUT URL (expires in 15 min)
3. App Server → Client: Return pre-signed URL
4. Client → S3: Upload file directly using pre-signed URL
5. S3 → SNS/Lambda: Trigger post-processing (resize, validate)
```

### When to Use

- Image/video uploads
- Document uploads
- Any file upload > 1 MB

---

## Pattern 2: Tiered Storage

### Architecture

```
Hot data (0-30 days)  → SSD / S3 Standard    (fast, expensive)
Warm data (30-90 days) → HDD / S3 IA          (moderate)
Cold data (90+ days)  → S3 Glacier            (slow, cheap)
Archive (1+ years)    → S3 Deep Archive       (very slow, very cheap)
```

### Implementation

- Lifecycle policies automate transitions
- Access patterns determine tiers
- Consider retrieval time requirements

---

## Pattern 3: Write-Ahead Log (WAL)

### Architecture

```
Write Request → Append to WAL (sequential, fast) → ACK to client
                        ↓ (periodically)
               Flush to data files (random I/O, slow)
```

### Why It Works

- Sequential writes are 100x faster than random writes
- WAL survives crashes — replay to recover state
- Used by: PostgreSQL, MySQL, Kafka, ZooKeeper

---

## Pattern 4: Log-Structured Storage

### Architecture

```
Writes → MemTable (in-memory sorted buffer)
              ↓ (flush when full)
         SSTable on disk (sorted, immutable)
              ↓ (background compaction)
         Merged SSTables (fewer, larger files)
```

### When to Use

- Write-heavy workloads
- Time-series data
- Log/event data
- Examples: Cassandra, RocksDB, LevelDB

---

## Pattern 5: Data Partitioning for Storage

### Time-Based Partitioning

```
logs_2024_01/
logs_2024_02/
logs_2024_03/
```

- Easy to archive old partitions
- Queries on recent data scan fewer files
- Common for: logs, metrics, events

### Hash-Based Partitioning

```
user_data/
├── shard_0/  (hash(user_id) % 4 == 0)
├── shard_1/
├── shard_2/
└── shard_3/
```

- Even distribution
- Parallel processing per shard

---

## Pattern 6: CQRS with Separate Storage

### Architecture

```
Write Path: App → Write to PostgreSQL (normalized, ACID)
                        ↓ (CDC / events)
Read Path:  App → Read from Elasticsearch (denormalized, fast search)
            App → Read from Redis (cached aggregations)
```

### When to Use

- Very different read and write patterns
- Need both search and transactional writes
- Example: E-commerce (write orders to Postgres, search products in Elasticsearch)

---

## Pattern 7: Content Delivery via Object Storage + CDN

### Architecture

```
Upload:  Client → Pre-signed URL → S3
Process: S3 event → Lambda → Resize/transcode → S3 (processed bucket)
Serve:   User request → CloudFront CDN → S3 (cache at edge)
```

### When to Use

- Static assets (images, CSS, JS)
- Video streaming
- File downloads
- Any content served to many users globally

---

## Pattern 8: Backup and Recovery

### Strategy: 3-2-1 Rule

- **3** copies of data
- **2** different storage media
- **1** offsite (different region/cloud)

### Implementation

```
Primary DB → Continuous replication → Replica (same region)
           → Daily snapshots → S3 (same region)
           → Cross-region replication → S3 (different region)
```

### Recovery Metrics

| Metric | Meaning |
|--------|---------|
| **RTO** (Recovery Time Objective) | Max acceptable downtime |
| **RPO** (Recovery Point Objective) | Max acceptable data loss (time) |

---

## Pattern 9: Sharded Blob Storage

### Problem

Single object store bucket can become a bottleneck with billions of objects.

### Solution

```
Object key: "user_123/avatar.jpg"
Shard: hash("user_123") % 256 → shard_42

Bucket: my-app-shard-042/user_123/avatar.jpg
```

### Why Shard

- Avoid S3 request rate limits per prefix
- Distribute metadata load
- Independent scaling per shard

---

## Pattern 10: Event-Sourced Storage

### Architecture

```
Commands → Event Store (append-only, immutable)
             │
             ├── Event 1: AccountCreated { id: 1 }
             ├── Event 2: MoneyDeposited { id: 1, amount: 100 }
             ├── Event 3: MoneyWithdrawn { id: 1, amount: 30 }
             └── ...

Current State: Replay events → { id: 1, balance: 70 }
Snapshots: Periodically save current state to avoid replaying all events
```

### When to Use

- Financial systems (complete audit trail)
- Collaborative editing (track all changes)
- Systems needing time-travel (view state at any point)
