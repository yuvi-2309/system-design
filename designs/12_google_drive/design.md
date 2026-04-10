# Design: Google Drive / Dropbox

## 1. Requirements

### Functional

- Upload / download files
- File sync across devices
- File sharing (with permissions)
- File versioning (revision history)
- Offline editing (sync when back online)

### Non-Functional

- **Reliability**: No data loss, 99.9999% durability
- **Availability**: 99.99%
- **Sync speed**: Changes appear on other devices in < 5 seconds
- **Scale**: 500M users, 100M DAU, 10B files total
- **Bandwidth efficient**: Minimize data transfer

---

## 2. Estimation

```
Total files: 10 billion
Avg file size: 500 KB
Total storage: 10B × 500 KB = 5 PB
With 3× replication: 15 PB

DAU: 100M
Files synced/user/day: 5
Sync QPS: 100M × 5 / 100K = 5,000 QPS
Peak: 15,000 QPS

Upload bandwidth: 5K × 500 KB = 2.5 GB/s
```

---

## 3. High-Level Design

```
         ┌──────────────┐
         │  Desktop /   │
         │  Mobile App  │
         └──────┬───────┘
                │
         ┌──────▼──────────┐
         │  API Gateway    │
         └──┬───────┬──────┘
            │       │
   ┌────────▼──┐ ┌──▼──────────┐
   │  Metadata │ │  Block      │
   │  Service  │ │  Service    │
   └─────┬─────┘ └──────┬──────┘
         │              │
   ┌─────▼─────┐  ┌─────▼──────┐
   │ Metadata  │  │ Block      │
   │ DB        │  │ Storage    │
   │ (SQL)     │  │ (S3)       │
   └───────────┘  └────────────┘
         │
   ┌─────▼─────────────┐
   │ Notification       │
   │ Service (sync)     │
   └────────────────────┘
```

---

## 4. Deep Dive

### Block-Level Sync (Key Innovation)

Instead of uploading the entire file on every change, split files into **blocks**.

```
File (10 MB) → Split into blocks of 4 MB each:
  Block 1: hash=abc123 (4 MB)
  Block 2: hash=def456 (4 MB)
  Block 3: hash=ghi789 (2 MB)

On edit (only middle section changes):
  Block 1: hash=abc123 → UNCHANGED (skip upload)
  Block 2: hash=xyz999 → CHANGED (upload only this block)
  Block 3: hash=ghi789 → UNCHANGED (skip upload)

Result: Upload only 4 MB instead of 10 MB
```

### Delta Sync

For even more efficiency, only upload the **delta** (diff) of changed blocks:

```
Block 2 old: [......changed_portion......]
Block 2 new: [......new_data.............]
Delta:       [differences only]

Upload: delta (much smaller than full block)
```

### File Upload Flow

```
1. Client detects file change (file watcher)
2. Client splits file into blocks (4 MB each)
3. Client computes hash for each block
4. Client → Metadata Service: "Here are my blocks: [abc, def, ghi]"
5. Metadata Service: "I already have abc and ghi. Upload only def."
6. Client → Block Service → S3: Upload block def
7. Block Service → Metadata Service: "Block def uploaded"
8. Metadata Service: Update file version, notify other devices
```

### File Download / Sync Flow

```
1. Notification Service → Client B: "file X changed"
2. Client B → Metadata Service: "What changed in file X?"
3. Metadata Service: "Block 2 changed. New hash: xyz999"
4. Client B: "I have old block 2 (def456). Need new one."
5. Client B → Block Service: Download block xyz999
6. Client B: Reconstruct file locally
```

### Metadata Service

```
file_metadata:
  file_id:      BIGINT (PK)
  user_id:      BIGINT
  filename:     VARCHAR(255)
  path:         VARCHAR(1000)
  size:         BIGINT
  file_hash:    VARCHAR(64)
  is_directory: BOOLEAN
  created_at:   TIMESTAMP
  modified_at:  TIMESTAMP

file_versions:
  version_id:   BIGINT (PK)
  file_id:      BIGINT (FK)
  block_list:   JSON  ["block_hash_1", "block_hash_2", ...]
  size:         BIGINT
  created_at:   TIMESTAMP
  created_by:   BIGINT

blocks:
  block_hash:   VARCHAR(64) (PK, content-addressable)
  storage_url:  VARCHAR(500)
  size:         INT
  ref_count:    INT  (for deduplication)
```

### Deduplication

```
Content-addressable storage:
  block_hash = SHA256(block_content)
  Same content → same hash → stored once

User A uploads "report.pdf" → blocks: [abc, def, ghi]
User B uploads same "report.pdf" → blocks: [abc, def, ghi]
→ No new storage needed! ref_count incremented
```

### Conflict Resolution

```
Scenario: User A and User B both edit file offline

User A: Edit → version 2a (parent: version 1)
User B: Edit → version 2b (parent: version 1)

Both sync:
  → Server detects conflict (two versions with same parent)
  → Keep both versions
  → Rename: "document.txt" and "document (conflict - User B).txt"
  → Notify both users to resolve manually
```

### Sync Notification

```
Long polling or WebSocket:
  Client → Server: "Notify me of changes"
  Server → Client: "file_id 123 changed, version 5"
  Client: Fetch new metadata → download changed blocks

Alternative: 
  Server → Push notification (mobile)
  Periodic polling (fallback)
```

### Sharing & Permissions

```
file_sharing:
  file_id:     BIGINT
  shared_with: BIGINT (user_id or group_id)
  permission:  ENUM('view', 'edit', 'owner')
  shared_by:   BIGINT
  created_at:  TIMESTAMP

Permission check:
  On every file access → check sharing table
  Cache permissions in Redis for hot files
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Storage | S3 (block storage) | Infinite scale, 11 nines durability |
| Sync unit | Block-level (4 MB) | Minimize upload/download size |
| Metadata DB | PostgreSQL | Relational (files, versions, shares) |
| Dedup | Content-addressable (hash) | Save storage, common in file sync |
| Sync notification | WebSocket + long poll | Real-time sync across devices |
| Conflict | Keep both + rename | User resolves (safest, no data loss) |
| Versioning | Store block list per version | Efficient (blocks shared across versions) |
