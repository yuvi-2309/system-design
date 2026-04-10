# Consistency & Availability Concepts

## 1. CAP Theorem (Recap)

In a distributed system experiencing a network partition, you must choose between:

| Choice | Meaning | Example |
|--------|---------|---------|
| **CP** | Reject requests to maintain consistency | MongoDB, HBase |
| **AP** | Serve requests with potentially stale data | Cassandra, DynamoDB |

**Key insight**: Partitions are rare but inevitable. The real question is: when everything is working (no partition), do you optimize for **consistency** or **latency**?

---

## 2. PACELC Theorem

Extension of CAP:

```
If Partition → choose Availability or Consistency
Else (normal) → choose Latency or Consistency
```

| System | During Partition | Normal Operation |
|--------|-----------------|-----------------|
| DynamoDB | PA (Available) | EL (Low Latency) |
| Cassandra | PA (Available) | EL (Low Latency) |
| MongoDB | PC (Consistent) | EC (Consistent) |
| PostgreSQL | PC (Consistent) | EC (Consistent) |
| Cosmos DB | Configurable | Configurable |

---

## 3. Consistency Models

### Strong Consistency

Every read returns the most recent write. All nodes see the same data at the same time.

```
Write(x=5) → acknowledged
Read(x) → always returns 5 (from any node, any time after)
```

- **Implementation**: Synchronous replication, quorum writes
- **Cost**: Higher latency, lower availability
- **Use when**: Financial transactions, inventory counts

### Eventual Consistency

If no new writes occur, all replicas will eventually converge to the same value.

```
Write(x=5) → acknowledged
Read(x) → might return old value briefly
... time passes ...
Read(x) → returns 5
```

- **Implementation**: Async replication
- **Cost**: Lower latency, higher availability
- **Use when**: Social media feeds, view counts, DNS

### Causal Consistency

Operations that are causally related are seen in the same order by all nodes. Concurrent operations may be seen in different orders.

```
User A: Write("Hello")     → seen by all before...
User A: Write("World")     → ...this (causal order preserved)
User B: Write("Goodbye")   → may be seen in any order relative to User A
```

### Read-Your-Writes Consistency

A user always sees their own writes (but may not see others' latest writes).

```
User writes profile update → reads profile → sees OWN update
Other users → may see old profile temporarily
```

- Implemented by routing user's reads to the same replica they wrote to
- Or by checking replication lag before reading

### Monotonic Read Consistency

Once a user reads a value, subsequent reads will never return an older value.

```
Read(x) → returns 5
Read(x) → returns 5 or newer (never 3 if 5 was already seen)
```

---

## 4. Consistency Levels (Tunable)

### Cassandra Consistency Levels

| Level | Quorum | Meaning |
|-------|--------|---------|
| ONE | 1 | Fastest, least consistent |
| QUORUM | N/2 + 1 | Strong consistency with R + W > N |
| ALL | N | Slowest, strongest, blocks if any node down |
| LOCAL_QUORUM | N/2 + 1 in local DC | Strong within datacenter |

### Quorum Math

```
N = total replicas (e.g., 3)
W = write quorum (e.g., 2)
R = read quorum (e.g., 2)

Strong consistency when: W + R > N
  2 + 2 = 4 > 3 ✅ → guarantees overlap → at least one read node has latest write
```

| W | R | Consistency | Trade-off |
|---|---|-------------|-----------|
| 1 | N | Strong reads, fast writes | Writes fast, reads slow |
| N | 1 | Strong writes, fast reads | Writes slow, reads fast |
| N/2+1 | N/2+1 | Balanced strong | Good balance |
| 1 | 1 | Eventual | Fastest, may be stale |

---

## 5. Consensus Algorithms

### Why Consensus?

Distributed nodes must agree on a value (e.g., who is the leader, what is the committed state).

### Raft (Easier to Understand)

#### Leader Election

```
1. All nodes start as Followers
2. If no heartbeat from Leader → Follower becomes Candidate
3. Candidate requests votes from all nodes
4. Majority votes → becomes Leader
5. Leader sends heartbeats to maintain authority
```

#### Log Replication

```
Client → Leader: Write(x=5)
  Leader: Append to log
  Leader → Followers: Replicate log entry
  Majority ACK → Leader commits → ACK client
  Leader → Followers: Commit notification
```

### Paxos

- More theoretical, harder to implement
- Proves minimum steps needed for consensus
- Variants: Multi-Paxos, Fast Paxos
- Used in: Google Chubby, Apache ZooKeeper (variant)

### Practical Consensus Systems

| System | Algorithm | Used By |
|--------|-----------|---------|
| **etcd** | Raft | Kubernetes |
| **ZooKeeper** | ZAB (Paxos variant) | Kafka, HBase, Hadoop |
| **Consul** | Raft | Service discovery |

---

## 6. Leader Election

### Why It Matters

Many distributed systems need a single leader for:

- Write coordination
- Task scheduling
- Resource locking

### Implementation Approaches

| Approach | How | Example |
|----------|-----|---------|
| **ZooKeeper/etcd** | Ephemeral nodes + watches | Kafka leader election |
| **Database lock** | Row-level lock or lease | Simple leader election |
| **Raft/Paxos** | Built-in consensus | etcd, CockroachDB |

### Lease-Based Election

```
Node A: Acquire lease (key="leader", TTL=30s)  → becomes leader
Node A: Renew lease every 10s
Node A: Fails to renew → lease expires
Node B: Acquires lease → becomes new leader
```

---

## 7. Distributed Locks

### Why Needed

Prevent concurrent access to shared resources across multiple nodes.

### Redis-Based Lock (Redlock)

```
ACQUIRE: SET lock_key unique_value NX EX 30  (set if not exists, 30s expiry)
RELEASE: if GET lock_key == unique_value then DEL lock_key
```

### Redlock Algorithm (Multiple Redis Nodes)

```
1. Try to acquire lock on N/2+1 Redis instances
2. If majority acquired within timeout → lock held
3. If not → release all acquired locks, retry
```

### ZooKeeper-Based Lock

```
1. Create ephemeral sequential node under /locks/
2. If your node has the lowest sequence → you have the lock
3. Otherwise → watch the next-lower node, wait
4. On release → delete your node
```

### Fencing Tokens

Prevent stale leader from making writes:

```
Lock acquisition returns monotonically increasing token
Storage rejects writes with token < last seen token
```

---

## 8. Vector Clocks and Conflict Resolution

### Problem

In a distributed system, how do you order events when clocks aren't synchronized?

### Vector Clocks

Each node maintains a vector of counters (one per node):

```
Node A: [A:1, B:0, C:0]
Node B: [A:0, B:1, C:0]
Node A sends to B: B updates → [A:1, B:2, C:0]
```

### Conflict Detection

| Relationship | Meaning |
|-------------|---------|
| V1 < V2 | V2 happened after V1 → V2 wins |
| V1 > V2 | V1 happened after V2 → V1 wins |
| V1 ∥ V2 | Concurrent — CONFLICT, needs resolution |

### Conflict Resolution Strategies

| Strategy | How | Example |
|----------|-----|---------|
| Last-Write-Wins (LWW) | Highest timestamp wins | Cassandra |
| Application-level | App resolves conflicts | DynamoDB |
| CRDTs | Automatic, conflict-free merge | Riak, Redis CRDT |
| Manual | User resolves | Git merge conflicts |

---

## 9. Two-Phase Commit (2PC)

### Why

Ensure all-or-nothing across multiple databases/services.

### Protocol

```
Phase 1: PREPARE
  Coordinator → All Participants: "Can you commit?"
  Participants → Coordinator: "Yes" (prepared) or "No" (abort)

Phase 2: COMMIT (if all said yes)
  Coordinator → All Participants: "Commit!"
  Participants → Coordinator: "Done"

Phase 2: ROLLBACK (if any said no)
  Coordinator → All Participants: "Abort!"
```

### Problems with 2PC

| Problem | Description |
|---------|-------------|
| Blocking | Participants block while waiting for coordinator |
| Coordinator SPOF | If coordinator crashes after prepare, participants stuck |
| Latency | Multiple round trips |
| Not partition-tolerant | Fails during network partition |

### Alternatives

- **Saga pattern** — compensating transactions
- **TCC (Try-Confirm-Cancel)** — reservation-based
- **Eventual consistency** — accept temporary inconsistency

---

## 10. Availability Concepts

### Measuring Availability

```
Availability = Uptime / (Uptime + Downtime)
```

| Nines | Availability | Downtime/Year |
|-------|-------------|---------------|
| 2 nines | 99% | 3.65 days |
| 3 nines | 99.9% | 8.77 hours |
| 4 nines | 99.99% | 52.6 minutes |
| 5 nines | 99.999% | 5.26 minutes |

### Achieving High Availability

| Strategy | Description |
|----------|-------------|
| Redundancy | Multiple instances of every component |
| Failover | Automatic switchover to backup |
| Health checks | Detect failures quickly |
| Load balancing | Distribute across healthy nodes |
| Multi-region | Survive datacenter failures |
| Graceful degradation | Serve partial functionality when components fail |

### SLA (Service Level Agreement)

- **SLA** — contractual guarantee to customers
- **SLO** — internal target (usually stricter)
- **SLI** — actual measured indicator

```
SLI: 99.95% requests completed < 200ms (measured)
SLO: 99.9% (internal target)
SLA: 99.5% (customer promise, with penalty)
```
