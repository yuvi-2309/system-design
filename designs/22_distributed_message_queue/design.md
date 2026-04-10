# Design: Distributed Message Queue (Kafka)

## 1. Requirements

### Functional

- Producers send messages to topics
- Consumers read messages from topics
- Consumer groups (parallel consumption)
- Message ordering within a partition
- Message retention (time-based or size-based)
- Replay: re-read old messages by offset

### Non-Functional

- **High throughput**: Millions of messages/sec
- **Low latency**: < 10ms end-to-end (producer → consumer)
- **Durability**: No message loss (replicated)
- **Scalability**: Horizontal scaling of topics/partitions
- **Ordering**: Guaranteed within partition

---

## 2. Estimation

```
Messages/sec: 1M producer writes
Avg message size: 1 KB
Write throughput: 1 GB/s
Replication factor: 3 → 3 GB/s disk writes
Retention: 7 days → 1 GB/s × 86400 × 7 = 604 TB
Partitions: 10,000 across cluster
Brokers: 50 nodes
```

---

## 3. High-Level Design

```
  Producers                        Consumers
  ┌──────┐ ┌──────┐              ┌──────┐ ┌──────┐
  │ P1   │ │ P2   │              │ C1   │ │ C2   │
  └──┬───┘ └──┬───┘              └──▲───┘ └──▲───┘
     │        │                     │        │
     └────┬───┘                     └────┬───┘
          │                              │
     ┌────▼──────────────────────────────┤
     │       Broker Cluster              │
     │  ┌─────────┐  ┌─────────┐        │
     │  │ Broker 1│  │ Broker 2│ ...    │
     │  │ P0(L)   │  │ P1(L)   │        │
     │  │ P1(F)   │  │ P0(F)   │        │
     │  └─────────┘  └─────────┘        │
     │                                   │
     │  Topic: "orders"                  │
     │  ┌────┐ ┌────┐ ┌────┐           │
     │  │ P0 │ │ P1 │ │ P2 │           │
     │  └────┘ └────┘ └────┘           │
     └──────────────────────────────────┘
```

---

## 4. Deep Dive

### Topic and Partitions

```
Topic: Logical category of messages (e.g., "user-events")
Partition: Ordered, immutable sequence of messages

Topic "orders" with 3 partitions:
  Partition 0: [msg0, msg1, msg4, msg7, ...]  → Broker 1 (Leader)
  Partition 1: [msg2, msg3, msg6, msg9, ...]  → Broker 2 (Leader)
  Partition 2: [msg5, msg8, msg10, ...]        → Broker 3 (Leader)

Partition assignment for messages:
  If key specified: hash(key) % num_partitions
    (all msgs with same key → same partition → ordered)
  If no key: round-robin
```

### Storage Engine (Log-Based)

```
Each partition = append-only log on disk

Segment files:
  partition-0/
    00000000000000000000.log   (messages 0 - 999,999)
    00000000000001000000.log   (messages 1,000,000 - ...)
    00000000000000000000.index (offset → file position)
    00000000000000000000.timeindex (timestamp → offset)

Write path:
  1. Append message to active segment (sequential write)
  2. OS page cache handles buffering
  3. fsync periodically (or per message for durability)

Read path:
  1. Consumer requests offset 500,000
  2. Binary search index → find segment file
  3. Seek to position in segment → read sequentially
  
Why fast?
  - Sequential I/O (not random) → 600 MB/s
  - Zero-copy: sendfile() syscall, OS sends directly to network socket
  - Page cache: recent data served from memory
```

### Replication

```
Replication factor = 3:
  Each partition has 1 leader + 2 followers

Write flow:
  Producer → Leader broker
  Leader appends to local log
  Followers pull from leader (async)

ISR (In-Sync Replicas):
  Replicas that are caught up with leader
  If follower falls behind → removed from ISR

Acks:
  acks=0: Don't wait (fire-and-forget, fastest)
  acks=1: Wait for leader write (default)
  acks=all: Wait for all ISR writes (strongest durability)

Leader election:
  If leader fails → controller picks new leader from ISR
  If ISR empty → either wait (lose availability) or pick any replica (may lose data)
    Configured: unclean.leader.election.enable
```

### Consumer Groups

```
Consumer Group: Set of consumers that cooperate
  Each partition assigned to exactly one consumer in group
  One consumer can handle multiple partitions

Group "payment-processors":
  Consumer A → Partition 0, Partition 1
  Consumer B → Partition 2

Rebalancing (consumer joins/leaves):
  Coordinator detects membership change
  Reassign partitions among consumers
  Consumers commit offsets before rebalance

Offset tracking:
  Consumer commits offset to __consumer_offsets topic
  On restart: resume from last committed offset
```

### Delivery Guarantees

```
At-most-once:
  Commit offset → process message
  If crash after commit but before processing → message lost

At-least-once:
  Process message → commit offset
  If crash after processing but before commit → reprocess
  Consumer must be idempotent

Exactly-once (Kafka Transactions):
  Producer: transactional ID + idempotent producer
  Consumer: read_committed isolation
  Atomic: produce + consume + offset commit in one transaction
```

### Message Routing and Filtering

```
Topic-level routing:
  Different message types → different topics

Partition-level routing:
  Same entity → same partition via key
  order_id as key → all events for order go to same partition

Consumer-side filtering:
  Consumer reads all messages from partition
  Filters in application code (no broker-side filtering)
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Storage | Append-only log segments | Sequential I/O, high throughput |
| Ordering | Per-partition only | Scalable parallelism |
| Replication | ISR-based async | Balance durability and performance |
| Consumer offsets | Stored in Kafka topic | Self-contained, replicated |
| Retention | Time or size based | Replay capability |
| Zero-copy | sendfile() | Eliminates user-space copy, ~10× faster |
