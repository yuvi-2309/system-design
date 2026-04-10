# Consistency & Availability Patterns

## Pattern 1: Quorum-Based Replication

### Architecture

```
Client → Write to 2 of 3 nodes (W=2)
Client → Read from 2 of 3 nodes (R=2)
W + R > N → 2 + 2 > 3 → guaranteed to see latest write
```

### Tuning

| Priority | W | R | Behavior |
|----------|---|---|----------|
| Fast writes | 1 | 3 | Write ack after 1 node, read all |
| Fast reads | 3 | 1 | Write all, read any 1 |
| Balanced | 2 | 2 | Compromise |

---

## Pattern 2: Leader-Follower with Failover

### Normal Operation

```
Client (writes) → Leader → replicates → Follower 1
                                       → Follower 2
Client (reads) → Follower 1 or Follower 2
```

### Failover

```
Leader fails → Follower with most recent data promoted → becomes new Leader
```

### Split-Brain Prevention

- Use fencing (STONITH — Shoot The Other Node In The Head)
- Or use consensus (Raft/ZooKeeper) for leader election

---

## Pattern 3: Eventual Consistency with Conflict Resolution

### Architecture

```
DC-1: Write(x=5) → replicate async → DC-2
DC-2: Write(x=7) → replicate async → DC-1

Conflict! x=5 and x=7 arrived at both DCs
```

### Resolution Strategies

| Strategy | How | When |
|----------|-----|------|
| LWW | Latest timestamp wins | Simple, acceptable data loss |
| Version vectors | Detect conflicts, resolve in app | Need correctness |
| CRDTs | Auto-merge (counters, sets) | Specific data types |
| Read repair | Fix stale reads on detection | Background consistency |

---

## Pattern 4: Read Repair

### How It Works

```
Read from 3 nodes:
  Node 1: x=5 (version 3)
  Node 2: x=5 (version 3)
  Node 3: x=3 (version 1) ← stale!

Return x=5 to client
Background: Update Node 3 with x=5 (version 3)
```

### When to Use

- Eventual consistency systems (Cassandra, DynamoDB)
- As a background consistency mechanism
- Combined with anti-entropy (merkle trees)

---

## Pattern 5: Saga Pattern for Distributed Transactions

### Choreography

```
Service A: Do action → Publish event
  → Service B: React → Publish event
    → Service C: React → Publish event

On failure: Each service publishes compensating events
  Service C: Undo → Service B: Undo → Service A: Undo
```

### Orchestration

```
Saga Orchestrator:
  Step 1: Service A.doAction()     → success
  Step 2: Service B.doAction()     → success
  Step 3: Service C.doAction()     → FAIL
  Compensate: Service B.undoAction() → Service A.undoAction()
```

---

## Pattern 6: Circuit Breaker for Availability

### States

```
[CLOSED] → error rate > threshold → [OPEN] → timer expires → [HALF-OPEN]
   ↑                                                              │
   └──────────── success ──────────────────────────────────────────┘
```

### Configuration

| Parameter | Typical Value |
|-----------|---------------|
| Error threshold | 50% error rate |
| Window size | 10 requests or 10 seconds |
| Open duration | 30-60 seconds |
| Half-open test | 1-3 requests |

---

## Pattern 7: Graceful Degradation

### Architecture

```
Normal: Full feature set available
           ↓ (recommendation service down)
Degraded: Show popular items instead of personalized recommendations
           ↓ (search service slow)
Degraded: Show cached results or simplified search
           ↓ (payment service down)
Degraded: Queue orders, process when recovered
```

### Implementation

- Feature flags to toggle functionality
- Fallback responses (cached/default data)
- Queue requests for later processing
- Show simplified UI

---

## Pattern 8: Bulkhead Isolation

### Architecture

```
[Thread Pool A: 50 threads] → Service A (healthy)
[Thread Pool B: 30 threads] → Service B (healthy)
[Thread Pool C: 20 threads] → Service C (DOWN)
                                ↑ Only Pool C is exhausted
                                  Pools A and B are unaffected
```

### Why It Works

- Failure in Service C doesn't consume all resources
- Other services continue operating
- Named after ship bulkhead compartments

---

## Pattern 9: Idempotency for At-Least-Once

### Problem

Retries can cause duplicate processing.

### Solution

```
Client: POST /payments { idempotency_key: "abc-123", amount: 100 }

Server:
  1. Check: Has "abc-123" been processed? → Yes → Return cached result
  2. No → Process payment → Store result with key "abc-123" → Return result
```

### Implementation

- Store idempotency key + result in database
- TTL on idempotency records (e.g., 24 hours)
- Use unique, client-generated keys (UUID)

---

## Pattern 10: Health Check and Heartbeat

### Health Check (Pull)

```
Load Balancer → every 10s → GET /health → Server
                                        → 200 = healthy
                                        → 5xx/timeout = unhealthy (after 3 failures)
```

### Heartbeat (Push)

```
Server → every 5s → "I'm alive" → Coordinator
  If no heartbeat for 15s → mark server as dead
```

### Deep vs Shallow Health Check

| Type | Checks | Response Time |
|------|--------|--------------|
| Shallow (`/health`) | Process alive | Fast (< 1ms) |
| Deep (`/health/ready`) | DB, cache, dependencies connected | Slower (ms) |
