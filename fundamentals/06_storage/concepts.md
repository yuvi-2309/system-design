# Storage Concepts

## 1. Storage Types Overview

| Type | Description | Latency | Capacity | Examples |
|------|-------------|---------|----------|----------|
| **Block Storage** | Raw blocks, attached to servers | µs-ms | TBs | AWS EBS, SAN |
| **File Storage** | Hierarchical file system | ms | TBs | NFS, EFS, NAS |
| **Object Storage** | Flat namespace, key-value blobs | ms | PBs | S3, GCS, Azure Blob |
| **In-Memory** | RAM-based | µs | GBs | Redis, Memcached |

---

## 2. Block Storage

### What It Is

Raw storage volumes that appear as disks to the OS. You format them with a file system (ext4, NTFS).

### Characteristics

- **Lowest latency** for I/O operations
- Attached to a single server (usually)
- Need to manage file system yourself
- Examples: AWS EBS, Azure Managed Disks, local SSDs

### Use Cases

- Database storage (PostgreSQL, MySQL data files)
- Boot volumes for VMs
- High-performance applications needing low-latency I/O

---

## 3. Object Storage

### What It Is

Flat namespace storage where each object has a unique key, data (blob), and metadata.

```
Bucket: my-app-images
├── users/avatar/user_123.jpg   (key → blob + metadata)
├── users/avatar/user_456.jpg
└── products/img/product_789.png
```

### Characteristics

- **Massively scalable** — petabytes+
- **High durability** — 99.999999999% (11 nines) for S3
- **HTTP API access** — PUT/GET via REST
- **No file system** — flat namespace (prefixes simulate folders)
- **Eventually consistent** (historically, S3 is now strongly consistent for new objects)

### Object Storage vs File Storage

| Feature | Object Storage | File Storage |
|---------|---------------|-------------|
| Access | HTTP API (REST) | POSIX (mount as drive) |
| Structure | Flat (key-value) | Hierarchical (directories) |
| Metadata | Rich, custom metadata | Limited (permissions, dates) |
| Modify | Replace entire object | Edit in place |
| Scale | Virtually unlimited | Limited by NAS/NFS |
| Best for | Static assets, backups | Shared file access, config |

---

## 4. Distributed File Systems

### HDFS (Hadoop Distributed File System)

```
Client → NameNode (metadata: which blocks on which DataNodes)
              ↓
        [DataNode 1] [DataNode 2] [DataNode 3]
        Block A       Block A      Block B
        Block B       Block C      Block C
```

- Designed for **large files** (GBs to TBs)
- **Write once, read many** — optimized for batch processing
- **3x replication** by default
- Block size: 128 MB (vs 4 KB for regular file systems)

### When to Use HDFS

- Big data processing (Hadoop, Spark)
- Data lakes
- Batch analytics

---

## 5. Data Lakes vs Data Warehouses

| Feature | Data Lake | Data Warehouse |
|---------|-----------|----------------|
| Schema | Schema-on-read (raw data) | Schema-on-write (structured) |
| Data types | Any (structured, unstructured) | Structured/semi-structured |
| Storage | Cheap (S3, HDFS) | Expensive (Redshift, BigQuery) |
| Processing | Batch + streaming | Mostly batch (SQL queries) |
| Use case | ML, raw data archive | BI, reporting, analytics |
| Examples | S3 + Spark, Delta Lake | Redshift, Snowflake, BigQuery |

### Data Lakehouse (Modern Approach)

Combines data lake (cheap storage, all data types) with data warehouse features (ACID, schema enforcement, SQL).

- Examples: Delta Lake, Apache Iceberg, Apache Hudi

---

## 6. Blob Storage for System Design

### Common Use Cases

| Use Case | How |
|----------|-----|
| User profile images | Store in S3, serve via CDN |
| Video uploads | Upload to S3, process via queue, serve via CDN |
| Log archives | Ship logs to S3 for long-term storage |
| Database backups | Automated snapshots to S3 |
| Static website | Host HTML/CSS/JS on S3 + CloudFront |

### Upload Patterns

#### Direct Upload

```
Client → App Server → S3
```

- Simple but app server is bottleneck

#### Pre-Signed URL Upload

```
Client → App Server: "I want to upload"
App Server → Generate pre-signed S3 URL → Return to client
Client → Upload directly to S3 using pre-signed URL
```

- **Preferred** — offloads bandwidth from app server
- Pre-signed URL expires after set time (e.g., 15 min)
- Can set size limits and content type restrictions

#### Multipart Upload

```
Large file (5+ GB):
  → Split into parts (5 MB - 5 GB each)
  → Upload parts in parallel
  → S3 assembles final object
```

- Required for files > 5 GB on S3
- Resumable — failed parts can be retried
- Faster — parallel uploads

---

## 7. Database Storage Engines

### B-Tree Based (Default for most RDBMS)

```
              [50]
            /      \
        [20,30]    [70,80]
       / |  \     / |  \
     [pages with actual data]
```

- Good for **read-heavy** workloads
- O(log n) reads and writes
- Examples: PostgreSQL, MySQL (InnoDB)

### LSM-Tree Based (Log-Structured Merge Tree)

```
Write → In-Memory Table (MemTable)
              ↓ (flush when full)
         SSTable L0 (sorted, on disk)
              ↓ (compaction)
         SSTable L1 (merged, larger)
              ↓
         SSTable L2 (merged, even larger)
```

- Good for **write-heavy** workloads
- Sequential writes (fast on SSDs and HDDs)
- Reads may check multiple levels
- Examples: Cassandra, RocksDB, LevelDB, HBase

### B-Tree vs LSM-Tree

| Feature | B-Tree | LSM-Tree |
|---------|--------|----------|
| Reads | Faster (single lookup) | Slower (check multiple levels) |
| Writes | Slower (random I/O) | Faster (sequential I/O) |
| Space | More (fragmentation) | Less (compaction) |
| Use case | Read-heavy OLTP | Write-heavy (logs, time-series) |

---

## 8. Replication and Durability

### How Data Survives

| Layer | Mechanism |
|-------|-----------|
| Application | Write-ahead log (WAL) |
| Storage | RAID configurations |
| Infrastructure | Replication across disks/nodes |
| Region | Cross-region replication |

### RAID Levels (Simplified)

| Level | How | Pros | Cons |
|-------|-----|------|------|
| RAID 0 | Striping | Fast | No redundancy |
| RAID 1 | Mirroring | Redundant | 50% capacity loss |
| RAID 5 | Striping + parity | Good balance | Slow rebuild |
| RAID 10 | Mirror + stripe | Fast + redundant | 50% capacity loss |

---

## 9. Storage Costs and Tiers

### AWS S3 Storage Classes (Example)

| Class | Use Case | Cost | Retrieval |
|-------|----------|------|-----------|
| S3 Standard | Frequently accessed | $$$ | Instant |
| S3 IA (Infrequent Access) | Monthly access | $$ | Instant |
| S3 Glacier Instant | Quarterly access | $ | Instant |
| S3 Glacier Flexible | Annual access | ¢ | Minutes-hours |
| S3 Glacier Deep Archive | Compliance/archive | ¢ | 12-48 hours |

### Lifecycle Policies

```
Day 0-30:  S3 Standard ($$$)
Day 31-90: S3 IA ($$)
Day 91+:   S3 Glacier ($)
Day 365+:  S3 Deep Archive (¢)
```

---

## 10. Content-Addressable Storage (CAS)

### Concept

Store data indexed by its content hash. Same content = same address/key.

```
hash(file_content) → storage_key
file "hello" → sha256 = "2cf24..." → stored at key "2cf24..."
```

### Properties

- **Deduplication** — Identical files stored once
- **Immutable** — Content at a hash never changes
- **Verifiable** — Re-hash to verify integrity

### Examples

- Git (content-addressed objects)
- IPFS (decentralized storage)
- Docker image layers
