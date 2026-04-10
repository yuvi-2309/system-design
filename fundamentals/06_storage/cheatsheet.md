# Storage Cheatsheet

## Storage Type Decision

| Need | Choose |
|------|--------|
| Database files, VMs | Block (EBS) |
| Shared file access | File (EFS, NFS) |
| Static assets, backups, media | Object (S3) |
| Cache, sessions | In-memory (Redis) |

## Object Storage (S3) Key Facts

- Durability: 99.999999999% (11 nines)
- Max object size: 5 TB
- Multipart upload: required for > 5 GB
- Access: HTTP REST API
- Flat namespace (prefixes simulate folders)

## Upload Patterns

```
Small files (< 1 MB)  → Direct upload through app server
Medium files (1-100 MB) → Pre-signed URL (client → S3 direct)
Large files (100 MB+)  → Multipart upload with pre-signed URLs
```

## Storage Engine

| Engine | Best For | Examples |
|--------|----------|----------|
| B-Tree | Read-heavy | PostgreSQL, MySQL |
| LSM-Tree | Write-heavy | Cassandra, RocksDB |

## Storage Tiers

```
Hot (SSD/$$$) → Warm (HDD/$$) → Cold (Glacier/$) → Archive (¢)
```

## Recovery Metrics

- **RTO**: Max downtime acceptable
- **RPO**: Max data loss acceptable
- **3-2-1**: 3 copies, 2 media, 1 offsite

## Key Patterns

| Pattern | When |
|---------|------|
| Pre-signed URL | File uploads |
| Tiered storage | Cost optimization |
| WAL | Durability/crash recovery |
| CDC + separate stores | Different read/write needs |
| CDN + Object Storage | Serving static content globally |

## Interview Keywords

- "**S3** for blob/object storage with pre-signed URL uploads"
- "**CDN** in front of S3 for global content delivery"
- "**Lifecycle policies** to move data to cheaper tiers"
- "**Pre-signed URLs** so clients upload directly to S3"
- "**LSM-tree** based storage for write-heavy workloads"
- "**WAL** for crash recovery and durability"
