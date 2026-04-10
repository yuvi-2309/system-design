# Design: Distributed Cache (Redis)

## 1. Requirements

### Functional

- GET / SET / DELETE key-value pairs
- TTL (time-to-live) per key
- Support various data structures (strings, hashes, lists, sorted sets)
- Atomic operations (INCR, DECR, SETNX)
- Pub/Sub messaging

### Non-Functional

- **Ultra-low latency**: < 1ms reads/writes
- **High throughput**: 100K+ operations/sec per node
- **High availability**: 99.99%
- **Scalability**: Scale to terabytes across cluster
- **Persistence**: Optional durability (RDB snapshots, AOF)

---

## 2. Estimation

```
Cluster size: 100 nodes
Memory per node: 64 GB → total: 6.4 TB
Operations: 100K/sec per node → 10M ops/sec cluster-wide
Avg key-value size: 1 KB
Keys per node: 64 GB / 1 KB = 64M keys
Total keys: 6.4 billion
```

---

## 3. High-Level Design

```
        ┌────────────────────────────────────┐
        │              Clients               │
        └───────────┬────────────────────────┘
                    │
        ┌───────────▼────────────────────────┐
        │          Client Library             │
        │  (consistent hashing → route)      │
        └───────────┬────────────────────────┘
                    │
    ┌───────────────┼───────────────────────┐
    ▼               ▼                       ▼
┌────────┐    ┌────────┐             ┌────────┐
│ Node 1 │    │ Node 2 │    ...      │ Node N │
│ Primary│    │ Primary│             │ Primary│
└───┬────┘    └───┬────┘             └───┬────┘
    │             │                      │
┌───▼────┐    ┌───▼────┐             ┌───▼────┐
│Replica │    │Replica │             │Replica │
└────────┘    └────────┘             └────────┘
```

---

## 4. Deep Dive

### Data Partitioning (Sharding)

```
How to distribute keys across N nodes?

Consistent Hashing with Hash Slots:
  Total: 16,384 hash slots (Redis Cluster approach)
  
  Key → CRC16(key) % 16384 → slot number → owning node
  
  Node 1: slots 0 - 5460
  Node 2: slots 5461 - 10922
  Node 3: slots 10923 - 16383

Adding a node:
  Redistribute ~1/N of slots from existing nodes to new node
  Live migration: move slots one at a time
  
Resharding:
  CLUSTER SETSLOT {slot} MIGRATING {target}
  MIGRATE keys from source to target
  CLUSTER SETSLOT {slot} NODE {target}
```

### In-Memory Data Structures

```
String: Simple key-value (SDS - Simple Dynamic String)
  GET, SET, INCR, DECR, APPEND

Hash: HashMap for structured objects
  HGET, HSET, HGETALL
  Encoding: ziplist (small) or hashtable (large)

List: Doubly linked list / quicklist
  LPUSH, RPUSH, LPOP, RPOP, LRANGE

Set: Unordered unique elements
  SADD, SREM, SMEMBERS, SINTER, SUNION

Sorted Set: Set with scores (skip list + hashtable)
  ZADD, ZRANGE, ZRANGEBYSCORE, ZRANK

Internal encoding optimization:
  Small collections → ziplist (compact memory)
  Large collections → native structure
```

### Single-Threaded Event Loop

```
Why single-threaded?
  - No lock contention
  - No context switching
  - All operations are in-memory (µs latency)
  - I/O multiplexing handles thousands of connections

Event loop:
  while true:
    events = epoll_wait(connections, timeout)
    for event in events:
      if event.readable:
        command = parse(event.data)
        result = execute(command)  // single-threaded
        buffer_response(result)
      if event.writable:
        send_buffered_response()

Multi-threaded I/O (Redis 6+):
  I/O threads: parse requests, write responses (parallel)
  Command execution: still single-threaded (serial)
```

### Replication

```
Primary-Replica (async by default):

1. Replica connects to primary
2. Full sync (first time):
   Primary: BGSAVE → RDB snapshot → send to replica
   Replica: load RDB, apply buffered commands
3. Ongoing: command propagation
   Primary executes write → sends command to replicas
   Replicas apply commands sequentially

Partial resync (reconnect after brief disconnect):
  Replication backlog (circular buffer, 1MB default)
  Replica sends offset → primary sends missed commands
```

### Persistence

```
RDB (Point-in-Time Snapshots):
  Fork process → child writes memory to disk
  + Compact file, fast restart
  - Data loss between snapshots

AOF (Append-Only File):
  Log every write command
  fsync policies: always / every-second / no
  AOF rewrite: compact log periodically
  + Minimal data loss (1 second)
  - Larger file, slower restart

Hybrid (Redis 4+):
  RDB format for base + AOF for recent commands
  Best of both: fast restart + minimal data loss
```

### Eviction Policies

```
When memory limit reached:

noeviction:      Return error on writes (default)
allkeys-lru:     Evict least recently used from all keys
volatile-lru:    Evict LRU from keys with TTL set
allkeys-lfu:     Evict least frequently used from all keys
volatile-lfu:    Evict LFU from keys with TTL set
allkeys-random:  Random eviction
volatile-random: Random from keys with TTL
volatile-ttl:    Evict keys nearest to expiry

Redis uses approximate LRU (sampled, not exact):
  Sample 5 keys → evict the oldest accessed
  Memory efficient: no linked list overhead
```

### Cluster Failover

```
Failure detection:
  Nodes exchange PING/PONG every 1 second
  If node doesn't respond in cluster-node-timeout → PFAIL
  If majority marks PFAIL → FAIL (confirmed)

Automatic failover:
  1. Replica of failed primary detects FAIL
  2. Replica starts election (Raft-like)
  3. Other primaries vote
  4. Winning replica promotes itself to primary
  5. Takes over hash slots of failed primary
  6. Cluster continues serving

Failover time: ~1-2 seconds
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Threading | Single-threaded execution | No locks, simple, fast |
| Partitioning | Hash slots (16384) | Flexible resharding |
| Replication | Async primary-replica | Performance (strong consistency optional) |
| Persistence | RDB + AOF hybrid | Fast restart + minimal data loss |
| Eviction | Approximate LRU/LFU | Memory efficient |
| Failover | Raft-like election | Automatic, fast recovery |
