# Design: YouTube / Video Streaming

## 1. Requirements

### Functional

- Upload videos
- Stream/watch videos (adaptive bitrate)
- Search videos
- Like, comment, subscribe
- Video recommendations

### Non-Functional

- **Scale**: 2B MAU, 800M DAU, 500M videos
- **Low latency**: Video starts playing in < 2 seconds
- **High availability**: 99.99%
- **Global**: Serve users worldwide with low buffering

---

## 2. Estimation

```
DAU: 800M
Videos watched/user/day: 5
Total views/day: 4B
Uploads/day: 500K

Upload storage:
  Avg video: 5 min, 300 MB (original)
  Daily: 500K × 300 MB = 150 TB/day (original)
  Transcoded (4 resolutions): 150 TB × 3 = 450 TB/day
  Yearly: ~164 PB

Streaming bandwidth:
  Concurrent viewers (5% of DAU): 40M
  Avg bitrate: 5 Mbps
  Total: 40M × 5 Mbps = 200 Tbps
  → CDN handles most of this

Stream QPS: 4B / 100K = 40,000 QPS (video start requests)
```

---

## 3. High-Level Design

```
Upload Flow:
  Client → API Server → Upload to S3 (original)
                              ↓
                    Transcoding Queue (SQS/Kafka)
                              ↓
                    Transcoding Workers (FFmpeg)
                              ↓
                    Transcoded Videos → S3
                              ↓
                    CDN (CloudFront) origin pull
                              ↓
                    Metadata updated in DB

Streaming Flow:
  Client → CDN Edge → [Cache HIT] → Stream video
                    → [Cache MISS] → S3 Origin → Cache + Stream
```

```
                   ┌──────────────┐
                   │   Client     │
                   └──────┬───────┘
                          │
                   ┌──────▼───────┐
                   │     CDN      │ ← (serves 95% of requests)
                   └──────┬───────┘
                          │ (cache miss)
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
   ┌────────────┐  ┌────────────┐  ┌────────────┐
   │  API       │  │  Stream    │  │  Search    │
   │  Server    │  │  Server    │  │  Service   │
   └─────┬──────┘  └────────────┘  └──────┬─────┘
         │                                │
   ┌─────▼──────┐                   ┌─────▼──────┐
   │  Video DB  │                   │ Elastic    │
   │ (metadata) │                   │ search     │
   └────────────┘                   └────────────┘
         │
   ┌─────▼──────┐     ┌──────────────┐
   │  S3 Blob   │     │ Transcoding  │
   │  Storage   │◄────│ Workers      │
   └────────────┘     └──────────────┘
```

---

## 4. Deep Dive

### Video Upload Flow

```
1. Client → API Server: Request upload URL
2. API Server → S3: Generate pre-signed URL
3. Client → S3: Upload video directly (multipart for large files)
4. S3 → Event notification → Transcoding Queue
5. Transcoding Workers:
   a. Download original from S3
   b. Transcode to multiple resolutions:
      - 240p, 360p, 480p, 720p, 1080p, 4K
   c. Generate thumbnails (every 5 seconds)
   d. Upload transcoded versions to S3
   e. Update video metadata in DB (status: "ready")
6. Notify user: "Video processing complete"
```

### Video Transcoding

```
FFmpeg pipeline:
  Original (4K, 2GB) → 
    1080p (500 MB) → HLS/DASH segments (10s each)
    720p  (250 MB) → HLS/DASH segments
    480p  (100 MB) → HLS/DASH segments
    360p  (50 MB)  → HLS/DASH segments

DAG (Directed Acyclic Graph) for parallel processing:
  Original → [Video split] → [Encode 1080p] → [Merge] → [Upload]
                            → [Encode 720p]  → [Merge] → [Upload]
                            → [Encode 480p]  → [Merge] → [Upload]
           → [Audio extract] → [Encode audio] → [Upload]
           → [Thumbnails] → [Upload]
```

### Adaptive Bitrate Streaming

```
Client player monitors bandwidth:
  Good connection (10 Mbps) → request 1080p segments
  Connection drops (2 Mbps) → switch to 480p segments
  Connection improves (5 Mbps) → switch to 720p segments

Protocol: HLS (HTTP Live Streaming) or DASH
Manifest file (.m3u8 / .mpd):
  #EXTM3U
  #EXT-X-STREAM-INF:BANDWIDTH=800000,RESOLUTION=640x360
  360p/playlist.m3u8
  #EXT-X-STREAM-INF:BANDWIDTH=1400000,RESOLUTION=1280x720
  720p/playlist.m3u8
  #EXT-X-STREAM-INF:BANDWIDTH=2800000,RESOLUTION=1920x1080
  1080p/playlist.m3u8
```

### Video Segments

```
video_1080p/
  ├── segment_001.ts (10 seconds)
  ├── segment_002.ts
  ├── segment_003.ts
  └── ...

Each segment: 2-10 seconds, independently playable
→ CDN caches individual segments
→ User can seek to any point (request that segment)
```

### Database Schema

```
videos:
  video_id:     BIGINT (PK, Snowflake)
  user_id:      BIGINT (INDEX)
  title:        VARCHAR(200)
  description:  TEXT
  status:       ENUM('uploading', 'processing', 'ready', 'failed')
  duration:     INT (seconds)
  view_count:   BIGINT
  like_count:   BIGINT
  created_at:   TIMESTAMP

video_files:
  video_id:     BIGINT (FK)
  resolution:   VARCHAR(10) ('360p', '720p', '1080p')
  url:          VARCHAR(500)
  size_bytes:   BIGINT
  codec:        VARCHAR(20)

users: id, username, subscriber_count, ...
comments: id, video_id, user_id, content, created_at
```

### View Counting

```
Challenge: Dedup views (same user refreshing shouldn't count multiple times)

Near real-time:
  View event → Kafka → Stream processor (Flink)
    → Dedup by (user_id, video_id, 24h window)
    → Aggregate count → Update DB asynchronously
    → Update cache (Redis) for display

Batch:
  View logs → Daily MapReduce job → accurate count → DB
```

### Recommendation System

```
Signals:
  - User watch history
  - Videos liked/disliked
  - Search queries
  - Demographics
  - Video metadata (tags, description)

Approaches:
  1. Collaborative filtering: "Users who watched X also watched Y"
  2. Content-based: Similar tags, categories, creators
  3. Trending: Popular videos in user's region
  4. ML model: Neural network combining all signals
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Storage | S3 | Virtually unlimited, durable |
| Streaming | HLS/DASH adaptive | Adjusts to network conditions |
| CDN | CloudFront/Akamai | 95% of traffic from edge |
| Transcoding | Async workers (FFmpeg) | CPU-intensive, don't block upload |
| View counting | Kafka + stream processing | Near real-time, deduplicated |
| Search | Elasticsearch | Full-text search on metadata |
| Metadata DB | PostgreSQL (sharded) | Relational data with complex queries |
