# Message Queue Patterns

## Pattern 1: Work Queue (Competing Consumers)

### Problem

Distribute tasks across multiple workers for parallel processing.

### Architecture

```
Producer → [Task Queue] → Worker 1 (processes task A)
                        → Worker 2 (processes task B)
                        → Worker 3 (processes task C)
```

### When to Use

- CPU-intensive tasks (image processing, ML inference)
- Background jobs (email sending, report generation)
- Rate-limited external API calls

### Implementation

- Workers ACK after successful processing
- Failed tasks re-queued or sent to DLQ
- Scale workers independently

---

## Pattern 2: Fan-Out / Fan-In

### Fan-Out (One to Many)

```
Event: "OrderPlaced"
  → Inventory Service (reserve stock)
  → Payment Service (charge customer)
  → Notification Service (send confirmation)
  → Analytics Service (track metrics)
```

### Fan-In (Many to One)

```
Sensor 1 ─┐
Sensor 2 ─┤──→ [Aggregation Queue] → Aggregator → Dashboard
Sensor 3 ─┘
```

### When to Use

- Fan-out: Event-driven architectures, webhooks
- Fan-in: Data aggregation, log collection

---

## Pattern 3: Request-Reply via Queue

### Architecture

```
Client → [Request Queue] → Server
                             ↓ (processes)
Client ← [Reply Queue]   ← Server
```

### Implementation

- Include `correlation_id` and `reply_to` queue in request message
- Client waits on reply queue filtered by correlation_id

### When to Use

- Async request-reply between microservices
- When HTTP isn't suitable (long-running processing)

---

## Pattern 4: Priority Queue

### Architecture

```
High Priority → [Priority Queue] → processed first
Low Priority  →                  → processed after high

Or: separate queues with weighted consumption
[High-Priority Queue] → 70% of consumer capacity
[Low-Priority Queue]  → 30% of consumer capacity
```

### When to Use

- Premium vs free tier users
- Critical vs non-critical notifications
- Real-time vs batch processing

---

## Pattern 5: Delayed / Scheduled Messages

### Architecture

```
Producer → [Queue with delay] → Consumer (receives after delay)
```

### Use Cases

| Scenario | Delay |
|----------|-------|
| Retry failed with backoff | 1s, 5s, 30s, 5min |
| Scheduled notifications | "Remind in 1 hour" |
| Timeout detection | "If not paid in 30 min, cancel order" |
| Rate limiting | Space out API calls |

### Implementation

- RabbitMQ: `x-delayed-message` plugin or TTL + DLQ trick
- SQS: `DelaySeconds` (up to 15 min)
- Kafka: Custom delay topic with timestamp check

---

## Pattern 6: Event Sourcing + Message Queue

### Architecture

```
Command → [Write Model] → Event Store (append-only log)
                              ↓ (publish events)
                         [Message Queue / Kafka]
                              ↓
                         [Read Model] (materialized views)
                         [Other Services] (react to events)
```

### When to Use

- Need complete audit trail
- Need to rebuild state from events
- CQRS architecture

---

## Pattern 7: Saga with Message Queue

### Choreography (Event-Based Saga)

```
Order Service: "OrderCreated" → [Queue]
  → Payment Service: process → "PaymentCompleted" → [Queue]
    → Inventory Service: reserve → "InventoryReserved" → [Queue]
      → Notification: send confirmation

If Payment fails: "PaymentFailed" → [Queue]
  → Order Service: cancel order (compensation)
```

### When to Use

- Distributed transactions across microservices
- No single coordinator wanted (choreography)
- Need compensating transactions on failure

---

## Pattern 8: Outbox Pattern

### Problem

Need to write to DB and publish event atomically. Dual write can fail inconsistently.

### Solution

```
1. Write data + event to DB in same transaction
   [orders table] + [outbox table]

2. Separate process reads outbox → publishes to queue → marks as published

DB Transaction:
  INSERT INTO orders (id, ...) VALUES (...)
  INSERT INTO outbox (event_type, payload) VALUES ('OrderCreated', {...})
```

### Why It Works

- Single atomic DB transaction (no distributed transaction)
- Outbox poller handles retries
- At-least-once delivery guaranteed

---

## Pattern 9: Claim Check Pattern

### Problem

Message payload is too large for the queue (e.g., files, images).

### Solution

```
Producer → Store large payload in S3 → Send reference (S3 URL) to queue
Consumer → Read reference from queue → Fetch payload from S3
```

### When to Use

- Message size exceeds queue limit
- Large payloads (images, documents, datasets)
- Want to keep queue lightweight

---

## Pattern 10: Poison Message Handling

### Problem

A malformed message causes consumer to crash repeatedly, blocking the queue.

### Solution

```
Main Queue → Consumer tries N times → Still fails
                                         ↓
                                    Dead Letter Queue
                                         ↓
                                    Alert + Manual Review
```

### Implementation

- Track retry count (in message header or separate store)
- After N retries (typically 3-5), move to DLQ
- Set up alerting on DLQ message count
- Build admin UI to inspect/replay DLQ messages
