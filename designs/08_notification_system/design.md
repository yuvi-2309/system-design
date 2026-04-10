# Design: Notification System

## 1. Requirements

### Functional

- Send push notifications (iOS, Android)
- Send SMS notifications
- Send email notifications
- Support notification preferences (opt-in/out per channel)
- Support rate limiting (don't spam users)
- Support scheduled notifications

### Non-Functional

- **High availability**: Notifications must be delivered
- **Low latency**: Real-time notifications in < 1 second
- **At-least-once delivery**: Never lose a notification
- **Scale**: 500M users, 2.5B notifications/day

---

## 2. Estimation

```
Notifications/day: 2.5 billion
  Push: 1.5B, Email: 800M, SMS: 200M

QPS: 2.5B / 100K = 25,000/s
Peak: 75,000/s

Notification size: ~500 bytes
Daily bandwidth: 25K × 500B = 12.5 MB/s
Storage (30 days): 2.5B × 500B × 30 = 37.5 TB
```

---

## 3. API Design

```
POST /api/v1/notifications
  Request: {
    "user_ids": [123, 456],
    "channels": ["push", "email"],
    "template": "order_shipped",
    "data": { "order_id": "789", "tracking": "..." },
    "scheduled_at": null  // or ISO timestamp
  }
  Response: { "notification_id": "abc", "status": "queued" }

GET /api/v1/users/{id}/notifications?cursor=abc&limit=20
  Response: { "notifications": [...], "next_cursor": "def" }

PUT /api/v1/users/{id}/preferences
  Request: { "push": true, "email": true, "sms": false }
```

---

## 4. High-Level Design

```
                   ┌────────────────┐
   Services ──────▶│  Notification  │
   (Order,         │    Service     │
    Payment,       └───────┬────────┘
    Marketing)             │
                           ▼
                   ┌────────────────┐
                   │   Validation   │ (rate limit, preferences, dedup)
                   └───────┬────────┘
                           │
                   ┌───────▼────────┐
                   │  Message Queue │ (Kafka)
                   └───┬───┬───┬───┘
                       │   │   │
              ┌────────┘   │   └─────────┐
              ▼            ▼             ▼
        ┌──────────┐ ┌──────────┐ ┌──────────┐
        │  Push    │ │  Email   │ │  SMS     │
        │  Worker  │ │  Worker  │ │  Worker  │
        └────┬─────┘ └────┬─────┘ └────┬─────┘
             │            │            │
             ▼            ▼            ▼
        ┌──────────┐ ┌──────────┐ ┌──────────┐
        │ APNs/FCM │ │ Sendgrid │ │ Twilio   │
        │          │ │ SES      │ │          │
        └──────────┘ └──────────┘ └──────────┘
```

---

## 5. Deep Dive

### Notification Flow

```
1. Caller (Order Service) → Notification Service: "Send order shipped notification"
2. Notification Service:
   a. Check user preferences → user opted into push? email?
   b. Rate limit check → not exceeding daily limit?
   c. Dedup check → haven't sent this exact notification recently?
   d. Render template with data
   e. Enqueue to Kafka (one message per channel)
3. Workers:
   a. Dequeue message
   b. Call third-party service (APNs, Sendgrid, Twilio)
   c. Handle response (success, retry, failure)
   d. Update notification status in DB
```

### Push Notifications

#### iOS (APNs - Apple Push Notification Service)

```
Worker → APNs endpoint → Apple servers → iOS device
Requires: device token (obtained during app registration)
Payload: { "aps": { "alert": "Order shipped!", "badge": 1, "sound": "default" } }
```

#### Android (FCM - Firebase Cloud Messaging)

```
Worker → FCM endpoint → Google servers → Android device
Requires: FCM registration token
Payload: { "to": "token", "notification": { "title": "...", "body": "..." } }
```

#### Device Token Management

```
device_tokens:
  user_id:     BIGINT
  device_token: VARCHAR(255)
  platform:    ENUM('ios', 'android')
  created_at:  TIMESTAMP
  is_active:   BOOLEAN
  
Index on user_id (get all devices for a user)
```

### Email Notifications

```
Email Template Engine:
  Template: "Hi {{name}}, your order {{order_id}} has shipped!"
  Data: { name: "John", order_id: "789" }
  → Rendered HTML email

Worker → Email Service (SES/Sendgrid)
  - Handle bounces (mark email as invalid)
  - Handle spam complaints (opt-out user)
  - Track open rates, click rates
```

### Rate Limiting

```
Rules:
  - Max 5 push notifications per hour per user
  - Max 3 SMS per day per user
  - Max 10 emails per day per user
  - Max 1 marketing email per week per user

Implementation:
  Redis: INCR user:{id}:push:hourly → if > 5: skip
         EXPIRE key 3600
```

### User Preferences

```
user_preferences:
  user_id:          BIGINT (PK)
  push_enabled:     BOOLEAN
  email_enabled:    BOOLEAN
  sms_enabled:      BOOLEAN
  marketing_push:   BOOLEAN
  marketing_email:  BOOLEAN
  quiet_hours_start: TIME  (e.g., 22:00)
  quiet_hours_end:   TIME  (e.g., 07:00)
  timezone:         VARCHAR
```

### Retry and Failure Handling

```
On failure:
  1. Exponential backoff: 1s, 2s, 4s, 8s, 16s
  2. Max retries: 5
  3. After max retries → Dead Letter Queue
  4. DLQ → alert + manual review

Failure types:
  - Transient: timeout, 5xx → retry
  - Permanent: invalid token, unsubscribed → don't retry, update DB
```

### Notification Templates

```
templates:
  id:          VARCHAR (PK, e.g., "order_shipped")
  channel:     ENUM('push', 'email', 'sms')
  subject:     VARCHAR (email only)
  body:        TEXT (with {{variables}})
  created_at:  TIMESTAMP
  
Example:
  id: "order_shipped"
  channel: "push"
  body: "Your order {{order_id}} has shipped! Track: {{tracking_url}}"
```

### Analytics

```
Track:
  - Sent count per channel
  - Delivered count
  - Open rate (email), click rate
  - Bounce rate, unsubscribe rate
  - Delivery latency (p50, p95, p99)

Store in time-series DB (InfluxDB/Prometheus)
Dashboard: Grafana
```

---

## 6. Database Schema

```
notifications:
  id:           BIGINT (PK)
  user_id:      BIGINT (INDEX)
  channel:      ENUM('push', 'email', 'sms')
  template_id:  VARCHAR
  content:      TEXT
  status:       ENUM('queued', 'sent', 'delivered', 'failed')
  created_at:   TIMESTAMP
  sent_at:      TIMESTAMP
  
INDEX on (user_id, created_at) for notification history
```

---

## 7. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Queue | Kafka | High throughput, retention for replay |
| Push service | APNs + FCM (direct) | Required by platforms |
| Email | SES/Sendgrid | Managed, handle bounces |
| Template engine | Server-side rendering | Consistent across platforms |
| Rate limiting | Redis counters | Fast, per-user tracking |
| Delivery guarantee | At-least-once + dedup | Never lose, handle duplicates |
