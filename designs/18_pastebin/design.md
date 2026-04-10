# Design: Pastebin

## 1. Requirements

### Functional

- Create a paste with text content → get a unique short URL
- Read a paste by URL
- Optional: expiration time, syntax highlighting, privacy (public/unlisted/private)
- Optional: user accounts, paste history

### Non-Functional

- **High availability**: 99.9%
- **Low latency**: Read in < 100ms
- **Scale**: 10M pastes/day, read-heavy (10:1 read:write)
- **Durability**: Don't lose pastes before expiration

---

## 2. Estimation

```
New pastes: 10M/day → 115/sec
Reads: 100M/day → 1,150/sec
Peak: 3× → 3,500 read QPS

Avg paste size: 10 KB
Storage/day: 10M × 10 KB = 100 GB/day → 36 TB/year
Retention: avg 6 months → ~18 TB active storage

Short URL: 8 char Base62 → 62^8 = 218 trillion unique URLs
```

---

## 3. High-Level Design

```
         ┌──────────┐
         │  Client   │
         └─────┬─────┘
               │
         ┌─────▼──────┐
         │ API Gateway │
         └─────┬──────┘
               │
       ┌───────┼─────────┐
       ▼                  ▼
  ┌─────────┐      ┌──────────┐
  │  Write  │      │  Read    │
  │ Service │      │ Service  │
  └────┬────┘      └────┬─────┘
       │                │
       ▼                ▼
  ┌─────────┐    ┌──────────┐
  │ Object  │    │  Cache   │
  │ Store   │    │ (Redis)  │
  │ (S3)    │    └────┬─────┘
  └─────────┘         │
       ▲              ▼
       └──────── ┌─────────┐
                 │ Metadata │
                 │ DB       │
                 └─────────┘
```

---

## 4. Deep Dive

### Create Paste Flow

```
POST /api/v1/pastes
Body: { content, expiration, syntax, visibility }

1. Generate unique short key (8 chars)
2. Store content in object storage (S3)
   Key: pastes/{short_key}
   Content-Type: text/plain
3. Save metadata in DB:
   { short_key, user_id, created_at, expires_at, syntax, visibility }
4. Return: https://paste.example.com/{short_key}
```

### Key Generation

```
Option A: Random Base62
  Generate random 8-char string
  Check DB for collision → retry if exists
  Collision probability: very low with 62^8 space

Option B: Pre-generated Keys (KGS)
  Background service pre-generates unique keys
  Store in DB table: keys(key, used)
  On paste creation: grab next unused key
  
Option C: Hash-based
  MD5(content + timestamp + user_id) → take first 8 chars Base62
  Collision handling needed
```

### Read Paste Flow

```
GET /api/v1/pastes/{short_key}

1. Check cache (Redis): GET paste:{short_key}
   → Hit: return content + metadata
2. Cache miss: query metadata DB
   → Check if expired: expires_at < now → return 404
   → Check visibility: private → verify auth
3. Fetch content from S3: GET pastes/{short_key}
4. Populate cache (TTL = min(remaining_expiry, 1 hour))
5. Return content with syntax highlighting info
```

### Expiration Cleanup

```
Option 1: Lazy deletion
  On read: check expires_at → if expired, return 404
  Background cleanup job (daily): delete expired entries

Option 2: TTL-based
  S3 lifecycle rules: auto-delete expired objects
  Redis: SET with TTL matching expiration
  DB: scheduled job to purge expired rows

CREATE INDEX idx_expires ON pastes(expires_at) 
  WHERE expires_at IS NOT NULL;

-- Cleanup job
DELETE FROM pastes WHERE expires_at < NOW() LIMIT 10000;
```

### Database Schema

```sql
pastes:
  short_key:     CHAR(8) (PK)
  user_id:       BIGINT (nullable, for anonymous)
  content_url:   VARCHAR (S3 path)
  syntax:        VARCHAR (language for highlighting)
  visibility:    ENUM('public','unlisted','private')
  created_at:    TIMESTAMP
  expires_at:    TIMESTAMP (nullable, NULL = never)
  view_count:    INT DEFAULT 0
  content_size:  INT (bytes)
```

### Content Storage

```
Why S3 instead of DB?
  - Paste content can be up to 10 MB
  - DB BLOBs are expensive and slow
  - S3 is cheap, durable, scalable
  - CDN integration for popular pastes

Content compression:
  - Compress with gzip before storing (text compresses well)
  - 10 KB → ~3 KB compressed
  - Decompress on read
```

---

## 5. API

```
POST   /api/v1/pastes              → Create paste
GET    /api/v1/pastes/{key}        → Read paste
DELETE /api/v1/pastes/{key}        → Delete paste (auth required)
GET    /api/v1/users/{id}/pastes   → List user's pastes
```

---

## 6. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Content storage | S3 | Cheap, durable, handles large content |
| Metadata | PostgreSQL | Structured queries, expiry indexes |
| Cache | Redis | Fast reads, TTL support |
| Key generation | Pre-generated (KGS) | No collisions, fast |
| Expiration | Lazy + background cleanup | Simple, reliable |
| Read path | Cache → DB → S3 | Minimize S3 reads |
