# Design: Key-Value Store

## 1. Requirements

### Functional

- `put(key, value)` — Store a key-value pair
- `get(key)` — Retrieve value by key
- `delete(key)` — Remove a key-value pair
- Support large values (up to 10 KB)

### Non-Functional

- **Low latency**: < 10ms for read/write
- **High availability**: 99.99%
- **Scalable**: Handle billions of key-value pairs
- **Tunable consistency**: Support both strong and eventual
- **Automatic partitioning**: Data distributed across nodes

---

## 2. Estimation

```
Total key-value pairs: 10 billion
Avg key size: 100 bytes
Avg value size: 10 KB
Total storage: 10B × 10 KB = 100 TB
With 3× replication: 300 TB

Read QPS:  500,000
Write QPS: 100,000
Peak:      1.5M read, 300K write
```

---

## 3. High-Level Design

```
Client → [Coordinator Node]
              │
         ┌────┼────────────┐
         ▼    ▼            ▼
     [Node 1] [Node 2] [Node 3] ... [Node N]
     
Each node: Consistent Hash Ring → owns a range of keys
           Replication → stores copies on next N-1 nodes
```

---

## 4. Deep Dive

### Data Partitioning (Consistent Hashing)

```
Hash Ring: 0 ─── Node A ─── Node B ─── Node C ─── 2^128
Key "user:123" → hash → maps to Node B's range
Replicas on: Node B (primary), Node C, Node A
```

### Data Replication

```
Replication factor N = 3
Key → placed on 3 consecutive UNIQUE physical nodes (clockwise on ring)
```

### Consistency — Quorum

```
N = 3 (replicas)
W = configurable write quorum
R = configurable read quorum

Strong consistency:  W=2, R=2 (W + R > N)
Eventual consistency: W=1, R=1 (fastest)
```

### Write Path

```
Client → Coordinator → Write to N replicas
  W=2: Wait for 2 ACKs → return success
  Remaining replica: async replication
```

### Read Path

```
Client → Coordinator → Read from R replicas
  R=2: Read from 2 nodes → compare versions → return latest
  If versions differ → read repair (update stale node)
```

### Storage Engine (Per Node)

#### LSM-Tree Based

```
Write → MemTable (in-memory, sorted) → When full, flush to SSTable (disk)

MemTable (RAM)
   ↓ flush
SSTable L0 (disk, immutable, sorted)
   ↓ compaction
SSTable L1 (merged, larger)
   ↓ compaction
SSTable L2 (merged, even larger)

Write-Ahead Log (WAL) for durability before MemTable
```

#### Read from LSM-Tree

```
1. Check MemTable (RAM) → found? return
2. Check Bloom filter for each SSTable → skip if definitely not there
3. Check SSTables from newest to oldest → found? return
```

### Conflict Resolution

#### Vector Clocks

```
Node A writes: [A:1]
Node B writes: [B:1]
Both write same key concurrently → conflict!

Versions: [A:1] and [B:1] are concurrent (neither dominates)
Resolution: Application resolves or Last-Write-Wins
```

#### Last-Write-Wins (LWW)

- Attach timestamp to each write
- Higher timestamp wins
- Simple but may lose data

### Failure Detection — Gossip Protocol

```
Every second, each node picks random node and exchanges heartbeat info:
  "I've heard from Node A at t=100, Node B at t=98, Node C at t=50"
  
If no heartbeat from Node C for 30s → suspect failure
If multiple nodes agree → confirm failure
```

### Handling Failures

#### Temporary: Sloppy Quorum + Hinted Handoff

```
Node C is down. Key should go to C.
Instead: Write to Node D (hint: "this is really for C")
When C recovers: D sends hinted data to C
```

#### Permanent: Anti-Entropy with Merkle Trees

```
Compare Merkle tree hashes between replicas:
  Hash mismatch at branch → drill down → find exact keys that differ → sync
  
Efficient: Only transfers differing data, not full dataset
```

---

## 5. Architecture Summary

```
┌──────────────────────────────────────────────┐
│              Key-Value Store Node             │
│                                              │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  │
│  │ Coordinator│  │ Failure  │  │  Gossip   │  │
│  │  (routes) │  │ Detector │  │  Protocol │  │
│  └─────┬─────┘  └──────────┘  └───────────┘  │
│        │                                     │
│  ┌─────▼──────────────────────────────────┐  │
│  │         Storage Engine (LSM-Tree)      │  │
│  │  ┌──────────┐  ┌────────────────────┐  │  │
│  │  │ MemTable │  │ SSTables (on disk) │  │  │
│  │  └──────────┘  └────────────────────┘  │  │
│  │  ┌──────────┐  ┌────────────────────┐  │  │
│  │  │   WAL    │  │  Bloom Filters     │  │  │
│  │  └──────────┘  └────────────────────┘  │  │
│  └────────────────────────────────────────┘  │
│                                              │
│  ┌──────────────┐  ┌──────────────┐         │
│  │ Replication  │  │ Merkle Trees │         │
│  │   Manager    │  │ (anti-entropy)│         │
│  └──────────────┘  └──────────────┘         │
└──────────────────────────────────────────────┘
```

---

## 6. Trade-Offs

| Decision | Choice | Trade-off |
|----------|--------|-----------|
| Partitioning | Consistent hashing + vnodes | Balanced load, minimal rebalancing |
| Replication | N=3, tunable W/R | Consistency vs latency control |
| Consistency | Quorum-based | W+R>N for strong, else eventual |
| Storage engine | LSM-Tree | Fast writes, slower reads |
| Conflict resolution | Vector clocks or LWW | Correctness vs simplicity |
| Failure detection | Gossip protocol | Decentralized, eventually accurate |
| Temporary failure | Sloppy quorum + hinted handoff | Availability during failures |
| Permanent failure | Merkle tree anti-entropy | Efficient sync |

---

## 7. Real-World Examples

| System | Key Features |
|--------|-------------|
| **Amazon DynamoDB** | Managed, single-digit ms, auto-scaling |
| **Apache Cassandra** | Wide-column, tunable consistency, leaderless |
| **Redis** | In-memory, sub-ms latency, rich data types |
| **Riak** | Dynamo-inspired, CRDTs, vector clocks |
| **etcd** | Strong consistency (Raft), used by K8s |
