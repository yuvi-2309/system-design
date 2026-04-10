# Message Queues Cheatsheet

## When to Use a Queue

- Async processing (don't block the user)
- Decouple services
- Absorb traffic spikes
- Guarantee processing (with retries)
- Fan-out events to multiple consumers

## Queue Technology Decision

| Need | Choose |
|------|--------|
| High throughput, replay, streaming | **Kafka** |
| Complex routing, priorities | **RabbitMQ** |
| Managed, simple, AWS | **SQS** |
| Real-time pub/sub, low latency | **Redis Pub/Sub** |
| Event bus, serverless | **AWS EventBridge** |

## Kafka vs RabbitMQ vs SQS

| | Kafka | RabbitMQ | SQS |
|-|-------|----------|-----|
| Model | Log-based | Queue-based | Queue-based |
| Throughput | Millions/s | Thousands/s | Thousands/s |
| Ordering | Per partition | Per queue | FIFO queue |
| Replay | ✅ | ❌ | ❌ |
| Managed | Confluent/MSK | CloudAMQP | AWS native |

## Delivery Guarantees

- **At-most-once**: Fire & forget (fastest, may lose)
- **At-least-once**: Retry until ACK (may duplicate)
- **Exactly-once**: At-least-once + idempotent consumer

## Key Patterns

| Pattern | Use Case |
|---------|----------|
| Work Queue | Distribute tasks to workers |
| Fan-Out | Notify multiple services |
| Outbox | Atomic DB write + event publish |
| Saga | Distributed transactions |
| DLQ | Handle poison messages |
| Claim Check | Large messages via reference |

## Kafka Key Concepts

```
Topic → Partitions → Messages (offset-based)
Producer → writes to partition (by key hash)
Consumer Group → each partition read by one consumer
Replication Factor → copies for durability
```

## Ordering

- Need order? → Single partition OR partition by key
- Don't need order? → Multiple partitions for parallelism

## Backpressure Strategies

- Bounded queue size
- Rate limit producers
- Auto-scale consumers
- Drop oldest (metrics/logs)

## Interview Keywords

- "**Kafka** for high-throughput event streaming"
- "**Consumer groups** for parallel processing"
- "**At-least-once delivery** with idempotent consumers"
- "**Dead letter queue** for failed messages"
- "**Outbox pattern** for atomic writes"
- "Messages **partitioned by user_id** for ordering"
- "**Backpressure** handled by auto-scaling consumers"
