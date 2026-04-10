# Message Queues Concepts

## 1. What Is a Message Queue?

A middleware that enables asynchronous communication between services. Producers send messages to a queue; consumers process them independently.

```
Producer → [Message Queue] → Consumer
```

### Why Use Message Queues?

| Benefit | Description |
|---------|-------------|
| **Decoupling** | Producer and consumer don't know about each other |
| **Async processing** | Producer doesn't wait for consumer to finish |
| **Load leveling** | Absorb traffic spikes, consumers process at own pace |
| **Reliability** | Messages persist even if consumer is down |
| **Scalability** | Add more consumers to increase throughput |

---

## 2. Messaging Models

### Point-to-Point (Queue)

```
Producer → [Queue] → Consumer 1 (gets message A)
                   → Consumer 2 (gets message B)
                   → Consumer 3 (gets message C)
```

- Each message consumed by **exactly one** consumer
- Load distribution across consumers
- Example: Task/job processing

### Publish-Subscribe (Pub/Sub)

```
Publisher → [Topic] → Subscriber 1 (gets ALL messages)
                    → Subscriber 2 (gets ALL messages)
                    → Subscriber 3 (gets ALL messages)
```

- Each message delivered to **all** subscribers
- Fan-out pattern
- Example: Event notifications, news feeds

### Consumer Groups (Kafka model)

```
Publisher → [Topic]
              ├── Partition 0 → Consumer Group A: Consumer 1
              ├── Partition 1 → Consumer Group A: Consumer 2
              └── Partition 2 → Consumer Group A: Consumer 3
                              → Consumer Group B: Consumer 4 (gets ALL)
```

- Within a consumer group: point-to-point (each partition → one consumer)
- Across consumer groups: pub/sub (each group gets all messages)

---

## 3. Delivery Guarantees

| Guarantee | Meaning | Mechanism | Use Case |
|-----------|---------|-----------|----------|
| **At-most-once** | May lose messages, never duplicate | Fire and forget | Metrics, logs |
| **At-least-once** | Never lose, may duplicate | ACK after processing, retry on failure | Most systems |
| **Exactly-once** | Never lose, never duplicate | Idempotency + dedup + transactions | Payments, financial |

### Achieving Exactly-Once (in practice)

True exactly-once is very hard. Common approach: **at-least-once + idempotent consumers**.

```
Consumer receives message → Check idempotency key (e.g., message ID in DB)
  → Already processed? Skip
  → Not processed? Process + record idempotency key
```

---

## 4. Message Ordering

### Why It Matters

Some operations must be processed in order:

- User actions (create → update → delete)
- Financial transactions
- Event sourcing

### How to Guarantee Order

| Strategy | How | Trade-off |
|----------|-----|-----------|
| Single partition | All messages to one partition | No parallelism |
| Partition by key | hash(order_id) → partition | Order within key |
| Sequence numbers | Consumer reorders by seq# | Consumer complexity |

---

## 5. Apache Kafka

### Architecture

```
[Producer] → [Kafka Cluster]
              ├── Broker 1
              │   ├── Topic A, Partition 0
              │   └── Topic B, Partition 1
              ├── Broker 2
              │   ├── Topic A, Partition 1
              │   └── Topic B, Partition 0
              └── Broker 3
                  ├── Topic A, Partition 2 (replica)
                  └── Topic B, Partition 2

[ZooKeeper / KRaft] ← cluster coordination

[Consumer Group] → reads from partitions
```

### Key Concepts

| Concept | Description |
|---------|-------------|
| **Topic** | Named feed/category of messages |
| **Partition** | Ordered, immutable sequence of messages within a topic |
| **Offset** | Position of a message within a partition |
| **Broker** | Kafka server that stores data |
| **Consumer Group** | Set of consumers sharing partition workload |
| **Replication Factor** | Number of copies of each partition |

### Why Kafka Is Fast

- **Sequential I/O**: Append-only log — sequential disk writes are fast
- **Page cache**: Leverages OS page cache for reads
- **Zero-copy**: Sends data directly from disk to network socket
- **Batching**: Producers batch messages, reduces network overhead
- **Compression**: Snappy, LZ4, GZIP on message batches

### Kafka vs Traditional Queue

| Feature | Kafka | RabbitMQ/SQS |
|---------|-------|-------------|
| Model | Log-based | Queue-based |
| Retention | Configurable (days/weeks) | Until consumed |
| Replay | ✅ (re-read from any offset) | ❌ (message deleted after ACK) |
| Throughput | Very high (millions/sec) | Moderate |
| Ordering | Per partition | Per queue |
| Consumer groups | ✅ | Limited |

---

## 6. RabbitMQ

### Architecture

```
Producer → Exchange → [Binding Rules] → Queue 1 → Consumer 1
                                      → Queue 2 → Consumer 2
```

### Exchange Types

| Type | Routing | Use Case |
|------|---------|----------|
| **Direct** | Exact routing key match | Task routing |
| **Fanout** | Broadcast to all queues | Notifications |
| **Topic** | Wildcard routing key match | Flexible routing |
| **Headers** | Match on message headers | Complex routing |

### When to Choose RabbitMQ

- Need complex routing logic
- Need message priority
- Need per-message acknowledgment
- Lower throughput requirements (thousands/sec)

---

## 7. Amazon SQS

### Two Queue Types

| Feature | Standard | FIFO |
|---------|----------|------|
| Throughput | Unlimited | 3,000 msg/sec (batched) |
| Ordering | Best-effort | Guaranteed |
| Dedup | ❌ (at-least-once) | ✅ (exactly-once) |
| Use case | General | Ordered processing |

### Key Features

- **Visibility timeout**: Message hidden from other consumers while being processed
- **Dead Letter Queue (DLQ)**: Failed messages after N retries go here
- **Long polling**: Reduces empty responses (cheaper)

---

## 8. Dead Letter Queues (DLQ)

### What It Is

A queue that stores messages that couldn't be processed after multiple attempts.

```
Main Queue → Consumer tries 3 times → Still fails → Dead Letter Queue
                                                        ↓
                                                    Manual review
                                                    or alerting
```

### Why It Matters

- Prevents poison messages from blocking the queue
- Enables debugging failed messages
- Provides a safety net

---

## 9. Backpressure

### Problem

Producer is faster than consumer → queue grows unbounded → memory/disk exhaustion.

### Solutions

| Strategy | How |
|----------|-----|
| **Bounded queue** | Reject/block when queue is full |
| **Rate limiting** | Limit producer send rate |
| **Auto-scaling consumers** | Add more consumers dynamically |
| **Drop oldest** | Discard old messages (acceptable for metrics) |
| **Producer backoff** | Producer slows down when queue is large |

---

## 10. Event-Driven Architecture

### Components

```
Event Source → Event Bus (Kafka/EventBridge) → Event Consumers
                                               ├── Service A
                                               ├── Service B
                                               └── Service C
```

### Event Types

| Type | Example | Description |
|------|---------|-------------|
| **Domain event** | OrderPlaced, UserRegistered | Business event |
| **Integration event** | PaymentProcessed | Cross-service communication |
| **Notification event** | EmailSent | Side effect completed |

### Benefits

- Services are loosely coupled
- Easy to add new consumers without changing producers
- Natural audit trail
- Temporal decoupling

### Challenges

- Eventual consistency (not immediate)
- Debugging distributed flows is harder
- Event schema evolution
- Idempotency requirements
