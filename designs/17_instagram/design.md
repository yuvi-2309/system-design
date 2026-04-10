# Design: Instagram / Photo Sharing

## 1. Requirements

### Functional

- Upload photos/videos with captions
- Follow/unfollow users
- News feed (photos from followed users, ranked)
- Like and comment on posts
- Stories (24-hour ephemeral content)
- Explore page (discover content)

### Non-Functional

- **High availability**: 99.99%
- **Low latency**: Feed loads in < 200ms
- **Scale**: 2B MAU, 500M DAU, 100M photos uploaded/day
- **Storage**: Never lose uploaded media
- **Eventual consistency**: Feed can be slightly delayed

---

## 2. Estimation

```
DAU: 500M
Photo uploads: 100M/day → 1,150 uploads/sec
Avg photo size: 2 MB (multiple resolutions stored → 5 MB total)
Storage/day: 100M × 5 MB = 500 TB/day = 182 PB/year

Feed reads: 500M × 10 opens/day = 5B reads/day → 58,000 QPS
Like/comment: 500M × 5/day = 2.5B/day → 29,000 QPS

CDN bandwidth: 58K QPS × 500 KB avg = 29 GB/s
```

---

## 3. High-Level Design

```
         ┌──────────┐
         │  Client   │
         └─────┬─────┘
               │
         ┌─────▼──────┐
         │   CDN      │ ← (photos, videos)
         └─────┬──────┘
               │
         ┌─────▼─────────────┐
         │   API Gateway     │
         └─────┬─────────────┘
               │
    ┌──────────┼──────────────────┐
    ▼          ▼                  ▼
┌────────┐ ┌──────────┐   ┌──────────┐
│ Upload │ │ Feed     │   │ Social   │
│Service │ │ Service  │   │ Service  │
└───┬────┘ └────┬─────┘   └────┬─────┘
    │           │              │
    ▼           ▼              ▼
┌──────┐  ┌─────────┐   ┌─────────┐
│ S3   │  │ Feed    │   │ Social  │
│      │  │ Cache   │   │ Graph   │
└──────┘  │ (Redis) │   │ DB      │
          └─────────┘   └─────────┘
```

---

## 4. Deep Dive

### Photo Upload Flow

```
1. Client requests pre-signed URL from Upload Service
2. Client uploads directly to S3 via pre-signed URL
3. S3 triggers event → Image Processing Pipeline:
   a. Generate thumbnails (150×150, 320×320, 640×640, 1080×1080)
   b. Strip EXIF data (privacy)
   c. Apply content moderation (ML model)
   d. Generate blurhash (placeholder while loading)
4. Upload Service writes post metadata to DB
5. Fan-out: push post to followers' feed caches
6. CDN caches photos at edge locations
```

### Feed Generation (Hybrid Fan-Out)

```
Fan-out on Write (for regular users):
  When user posts → push to each follower's feed cache
  feed:{user_id} → Sorted Set in Redis (score = timestamp)

Fan-out on Read (for celebrities, >100K followers):
  Don't push to all followers (too expensive)
  When follower reads feed → merge celebrity posts on the fly

Feed Assembly:
  1. Get pre-computed feed from Redis (fan-out-on-write results)
  2. Get list of celebrity followings
  3. Fetch recent posts from each celebrity
  4. Merge and rank all posts
  5. Return top N
```

### Feed Ranking

```
score = w1 × interest_score      (how much you engage with this user)
      + w2 × recency_score       (time decay)
      + w3 × popularity_score    (likes_count, comments_count)
      + w4 × content_type_score  (video > carousel > photo)
      + w5 × relationship_score  (close friends, family)

ML model predicts P(engagement) for each post
Sort by predicted engagement probability
```

### Stories

```
- 24-hour TTL
- Stored separately from regular posts
- Redis sorted set per user: stories:{user_id}
  Score = expiry_timestamp
  Cleanup: remove entries where score < now

Tray (story circles at top):
  For each user you follow:
    Check if they have active stories
    → Redis: EXISTS stories:{followed_user_id}
  Cached in user's session for 5 minutes
```

### Explore Page

```
Sources:
  - Posts liked by people you follow
  - Posts popular in your location/demographic
  - Posts from accounts similar to ones you follow
  - Trending content (high engagement velocity)

Personalization:
  - Collaborative filtering: users similar to you liked X
  - Content-based: posts visually similar to posts you liked
  - Embedding models: user embedding × post embedding → score
```

### Database Schema

```sql
users:
  user_id:       BIGINT (PK)
  username:      VARCHAR (unique)
  profile_pic:   VARCHAR (S3 URL)

posts:
  post_id:       BIGINT (PK, Snowflake ID)
  user_id:       BIGINT
  media_urls:    JSONB
  caption:       TEXT
  location:      VARCHAR
  created_at:    TIMESTAMP

follows: (graph DB or wide-column)
  follower_id:   BIGINT
  followee_id:   BIGINT

likes: (Cassandra — write-heavy)
  post_id:       BIGINT
  user_id:       BIGINT
  created_at:    TIMESTAMP

comments: (Cassandra)
  post_id:       BIGINT
  comment_id:    BIGINT (Snowflake ID)
  user_id:       BIGINT
  text:          TEXT
  created_at:    TIMESTAMP
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Media storage | S3 + CDN | Durable, globally distributed |
| Upload | Pre-signed URL (direct) | Avoid proxying large files |
| Feed | Hybrid fan-out | Performance for both regular and celebrity users |
| Feed cache | Redis sorted sets | Fast O(log N) insert/read, TTL support |
| Feed ranking | ML-based scoring | Maximizes engagement |
| Likes/Comments | Cassandra | Write-heavy, time-series access |
| Stories | Redis with TTL | Auto-cleanup, fast reads |
