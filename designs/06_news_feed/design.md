# Design: News Feed / Twitter Timeline

## 1. Requirements

### Functional

- User can post tweets/status updates (text, images)
- User can follow/unfollow other users
- Home feed: aggregated posts from followed users, reverse chronological
- Support for ranking/algorithmic feed

### Non-Functional

- **Low latency**: Feed loads in < 200ms
- **High availability**: 99.99%
- **Scale**: 300M DAU, 600M tweets/day
- **Eventual consistency**: Slight delay in feed is acceptable

---

## 2. Estimation

```
DAU: 300M
Tweets/day: 600M
Avg followers per user: 200
Avg tweet size: 250 bytes (text) + media reference

Write QPS: 600M / 100K = 6,000 QPS
Feed read QPS: 300M × 10 feed loads / 100K = 30,000 QPS
Peak read: 90,000 QPS

Storage:
  Tweet text: 600M × 250B = 150 GB/day
  5-year: 274 TB

Feed cache: 300M users × 20 tweets × 100B (tweet ref) = 600 GB
```

---

## 3. API Design

```
POST /api/v1/tweets
  Request: { "content": "Hello world", "media_ids": ["m1"] }
  Response: { "tweet_id": "123", "created_at": "..." }

GET /api/v1/feed?cursor=abc&limit=20
  Response: { "tweets": [...], "next_cursor": "def" }

POST /api/v1/follow
  Request: { "followee_id": "456" }
  Response: { "status": "success" }

GET /api/v1/users/{id}/tweets?cursor=abc&limit=20
  Response: { "tweets": [...], "next_cursor": "def" }
```

---

## 4. High-Level Design

```
                    ┌──────────┐
                    │  Client   │
                    └─────┬─────┘
                          │
                    ┌─────▼──────────┐
                    │  API Gateway   │
                    └─────┬──────────┘
                          │
              ┌───────────┼──────────────┐
              ▼           ▼              ▼
        ┌──────────┐ ┌──────────┐ ┌───────────┐
        │ Post     │ │ Feed     │ │ User      │
        │ Service  │ │ Service  │ │ Service   │
        └────┬─────┘ └────┬─────┘ └───────────┘
             │            │
        ┌────▼─────┐ ┌────▼─────┐
        │ Post DB  │ │ Feed     │
        │          │ │ Cache    │
        └────┬─────┘ │ (Redis)  │
             │       └──────────┘
        ┌────▼─────┐
        │ Fan-out  │
        │ Service  │
        └──────────┘
```

---

## 5. Deep Dive: Fan-Out Strategies

### Fan-Out on Write (Push Model)

```
User A posts tweet → Fan-out Service:
  1. Get all followers of User A (e.g., 500 followers)
  2. For each follower, insert tweet into their feed cache
     follower_1.feed → prepend tweet
     follower_2.feed → prepend tweet
     ...
     follower_500.feed → prepend tweet
```

| Pros | Cons |
|------|------|
| Feed read is fast (pre-computed) | Slow for users with millions of followers |
| Simple read path | Wasted work if follower never reads feed |
| | Hot user problem (celebrity post = fan-out to millions) |

### Fan-Out on Read (Pull Model)

```
User B opens feed:
  1. Get list of users B follows
  2. For each followed user, get their recent tweets
  3. Merge and sort all tweets by time
  4. Return top N
```

| Pros | Cons |
|------|------|
| No wasted write effort | Slow read (merge N lists in real-time) |
| Works for celebrity users | High latency at read time |
| Fresh data always | Complex read path |

### Hybrid Approach (RECOMMENDED)

```
Regular users (< 10K followers): Fan-out on Write
  → Pre-compute followers' feeds

Celebrity users (> 10K followers): Fan-out on Read
  → Don't fan-out; merge at read time

Feed read:
  1. Get pre-computed feed from cache (fan-out on write results)
  2. Get recent tweets from followed celebrities (fan-out on read)
  3. Merge both, rank, return
```

---

## 6. Feed Ranking

### Simple: Reverse Chronological

```
ORDER BY created_at DESC LIMIT 20
```

### Algorithmic Ranking

```
Score = f(engagement_signals, user_affinity, recency, content_type)

Factors:
  - Likes, retweets, replies (engagement)
  - User interaction frequency (affinity)
  - Recency (decay over time)
  - Content type (image > text, for some users)
  - Diversity (don't show 10 posts from same user)
```

---

## 7. Database Design

### Tweets Table (Sharded by tweet_id)

```
tweets:
  tweet_id:    BIGINT (PK, Snowflake ID)
  user_id:     BIGINT
  content:     TEXT
  media_urls:  JSON
  created_at:  TIMESTAMP
  like_count:  INT
  retweet_count: INT
```

### User Follows (Sharded by follower_id)

```
follows:
  follower_id: BIGINT
  followee_id: BIGINT
  created_at:  TIMESTAMP
  PRIMARY KEY: (follower_id, followee_id)
```

### Feed Cache (Redis)

```
Key: feed:{user_id}
Value: Sorted Set of (tweet_id, timestamp)
  → ZREVRANGE feed:123 0 19  (get top 20 tweets)

Max feed size: Keep last 800 tweets per user
```

### Database Choice

| Data | Store | Why |
|------|-------|-----|
| Tweets | Cassandra / DynamoDB | Write-heavy, time-sorted, partitioned by user_id |
| Follows | PostgreSQL / Cassandra | Graph-like, need both directions |
| Feed cache | Redis Sorted Sets | Fast reads, sorted by timestamp |
| Media | S3 + CDN | Blob storage |
| Search | Elasticsearch | Full-text search on tweets |

---

## 8. Media Handling

```
Upload Flow:
  Client → Pre-signed URL → S3
  Client → Post Service: { content, media_urls: [s3://...] }
  
Serving:
  Feed contains media URLs → CDN-fronted S3 → Client
```

---

## 9. Notification Flow

```
User A posts → Fan-out Service
  → Write to followers' feed caches
  → Push notification service → APNs/FCM → Mobile devices
```

---

## 10. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Fan-out | Hybrid (write + read) | Balance between celebrity and regular users |
| DB for tweets | Cassandra | Write-heavy, distributed, time-sorted |
| Feed storage | Redis Sorted Set | O(log N) inserts, O(1) range reads |
| Media | S3 + CDN | Scalable, global delivery |
| Feed ranking | Chronological first, then ML | Start simple, add complexity later |
| Consistency | Eventual | Feed doesn't need real-time accuracy |
