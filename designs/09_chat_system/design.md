# Design: Chat System (WhatsApp / Messenger)

## 1. Requirements

### Functional

- 1-on-1 messaging
- Group messaging (up to 500 members)
- Online/offline status (presence)
- Message delivery status (sent, delivered, read)
- Media sharing (images, videos, files)
- Push notifications for offline users

### Non-Functional

- **Low latency**: Messages delivered in < 100ms
- **Reliability**: No message loss (at-least-once delivery)
- **Ordering**: Messages appear in order within a chat
- **Scale**: 500M DAU, 50 messages/user/day

---

## 2. Estimation

```
DAU: 500M
Messages/day: 500M × 50 = 25 billion
Message size: 200 bytes (text avg)

Write QPS: 25B / 100K = 250,000 QPS
Peak: 750,000 QPS

Storage:
  Daily: 25B × 200B = 5 TB/day
  Yearly: 1.8 PB
  5-year: 9 PB

WebSocket connections:
  500M concurrent (peak)
  At 50K per server = 10,000 WebSocket servers
```

---

## 3. API Design

```
# REST APIs
POST /api/v1/messages
  Request: { "chat_id": "abc", "content": "Hello!", "type": "text" }
  Response: { "message_id": "m1", "timestamp": "..." }

GET /api/v1/chats/{chat_id}/messages?cursor=abc&limit=50
  Response: { "messages": [...], "next_cursor": "def" }

POST /api/v1/groups
  Request: { "name": "Friends", "member_ids": [1, 2, 3] }
  Response: { "group_id": "g1" }

# WebSocket Events
ws://chat.example.com/ws
  → { "type": "message", "chat_id": "abc", "content": "Hello!" }
  ← { "type": "message", "from": 456, "content": "Hi!", "timestamp": "..." }
  ← { "type": "status", "user_id": 456, "status": "online" }
  ← { "type": "ack", "message_id": "m1", "status": "delivered" }
```

---

## 4. High-Level Design

```
         ┌──────────┐      ┌──────────┐
         │ Client A │      │ Client B │
         └─────┬────┘      └────┬─────┘
               │   WebSocket    │
         ┌─────▼────────────────▼─────┐
         │      WebSocket Servers     │
         │   (Chat Server Cluster)    │
         └──────┬──────────┬──────────┘
                │          │
         ┌──────▼──┐  ┌───▼──────────┐
         │ Message │  │   Presence   │
         │  Queue  │  │   Service    │
         │ (Kafka) │  │   (Redis)    │
         └──────┬──┘  └──────────────┘
                │
         ┌──────▼──────────────┐
         │    Message Store    │
         │  (Cassandra/HBase)  │
         └──────┬──────────────┘
                │
         ┌──────▼──────────────┐
         │  Push Notification  │
         │  Service (offline)  │
         └─────────────────────┘
```

---

## 5. Deep Dive

### WebSocket Connection Management

```
Client connects → WebSocket Server assigns connection
Connection Registry (Redis):
  user_123 → ws_server_5:connection_abc
  user_456 → ws_server_2:connection_def
```

#### Why WebSockets?

- Full-duplex (both send and receive)
- Persistent connection (no repeated handshakes)
- Low overhead per message
- Real-time delivery

#### Connection Assignment

```
Client → Load Balancer → WebSocket Server
  Sticky connection: client stays on same server
  If server dies: client reconnects, gets new server
```

### 1-on-1 Message Flow

```
1. User A sends message via WebSocket → WS Server 5
2. WS Server 5:
   a. Store message in Message Queue (Kafka)
   b. Look up User B's WS server in Redis
3. Is User B online?
   YES → Forward message to User B's WS server → deliver via WebSocket
   NO  → Send push notification via Push Service
4. Message persisted to Cassandra (async from queue)
5. Send ACK to User A: "message sent"
6. When User B receives: send ACK → "delivered"
7. When User B reads: send ACK → "read"
```

### Group Message Flow

```
1. User A sends message to group G1
2. Lookup group members: [A, B, C, D, E]
3. For each member (except A):
   a. Look up member's WS server
   b. Online? → forward via WebSocket
   c. Offline? → push notification
4. Store one copy in group's message stream

Note: Small groups (< 500) → fan-out on write is fine
      Large groups → use message queue for fan-out
```

### Message Storage

```
messages:
  chat_id:    VARCHAR (partition key)
  message_id: BIGINT (Snowflake, clustering key, sorted)
  sender_id:  BIGINT
  content:    TEXT
  type:       ENUM('text', 'image', 'video', 'file')
  media_url:  VARCHAR (nullable)
  created_at: TIMESTAMP
  
PRIMARY KEY: (chat_id, message_id)
→ All messages for a chat are co-located
→ message_id is time-sorted (Snowflake)
→ Efficient range query: get last 50 messages
```

**Database**: Cassandra or HBase

- Write-heavy workload (250K writes/sec)
- Time-series access pattern (recent messages)
- Horizontal scaling with consistent hashing

### Message Delivery Status

```
States: sent → delivered → read

Tracking:
  message_status:
    message_id: BIGINT
    recipient_id: BIGINT
    status: ENUM('sent', 'delivered', 'read')
    updated_at: TIMESTAMP

Flow:
  1. Message stored → status = "sent" → ACK to sender
  2. Delivered to recipient's device → "delivered" → notify sender
  3. Recipient opens chat → "read" → notify sender (blue ticks)
```

### Presence (Online/Offline Status)

```
Redis:
  Key: presence:{user_id}
  Value: { "status": "online", "last_seen": timestamp }
  TTL: 60 seconds

Heartbeat:
  Client → every 30s → WS Server → update Redis TTL
  If TTL expires → user is offline

Presence fan-out:
  When user goes online/offline:
    → Notify friends who are online (limit fan-out to close contacts)
```

### Offline Message Sync

```
When user comes online:
  1. Client sends last_message_id it has
  2. Server queries: messages WHERE chat_id IN (user's chats) AND id > last_message_id
  3. Return all missed messages
  4. Update delivery status for all retrieved messages
```

### End-to-End Encryption

```
Signal Protocol (used by WhatsApp):
  1. Each user has public/private key pair
  2. Sender encrypts with recipient's public key
  3. Server stores encrypted message (cannot read it)
  4. Recipient decrypts with private key

Key exchange: 
  Public keys stored on server
  Client fetches recipient's public key before first message
```

### Media Sharing

```
Upload:
  Client → Pre-signed URL → Upload to S3
  Client → Send message with media_url

Download:
  Recipient receives message → download media from CDN (fronting S3)
  
Thumbnail: Generate thumbnails server-side for preview
```

---

## 6. Database Design

### Chat Metadata

```
chats:
  chat_id:     VARCHAR (PK)
  type:        ENUM('1on1', 'group')
  name:        VARCHAR (nullable, for groups)
  created_at:  TIMESTAMP

chat_members:
  chat_id:     VARCHAR
  user_id:     BIGINT
  role:        ENUM('admin', 'member')
  joined_at:   TIMESTAMP
  PRIMARY KEY: (chat_id, user_id)
  INDEX on: (user_id) → get all chats for a user
```

---

## 7. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Protocol | WebSocket | Full-duplex, low latency, persistent |
| Message DB | Cassandra | Write-heavy, time-sorted, scalable |
| Presence | Redis with TTL | Fast, automatic expiry |
| Media | S3 + CDN | Scalable blob storage |
| Queue | Kafka | High throughput, ordered per partition |
| Encryption | Signal Protocol (E2E) | Privacy, industry standard |
| Group fan-out | Fan-out on write | Groups are small (< 500) |
| Connection registry | Redis | Fast lookup, shared across WS servers |
