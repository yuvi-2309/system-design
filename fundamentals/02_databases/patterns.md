# Database Patterns

## Pattern 1: Read Replica Pattern

### Problem

Read-heavy workloads overwhelm a single database.

### Solution

```
Client (writes) → Primary DB
Client (reads)  → Read Replica 1
                → Read Replica 2
                → Read Replica 3
```

### Implementation Notes

- Route writes to primary, reads to replicas
- Accept slight replication lag (eventual consistency for reads)
- Promote replica to primary on failover

### When to Use

- Read-to-write ratio > 10:1
- Acceptable to read slightly stale data
- Scaling read throughput

---

## Pattern 2: Sharding Pattern

### Problem

Single database can't handle the data volume or write throughput.

### Solution

Distribute data across multiple database instances.

### Choosing a Shard Key

Good shard key properties:

- **High cardinality** — Many distinct values
- **Even distribution** — No hotspots
- **Query alignment** — Most queries include shard key

| Shard Key | Good For | Bad For |
|-----------|----------|---------|
| user_id | User-scoped queries | Cross-user analytics |
| order_id | Order lookups | User order history |
| geo_region | Geo-localized queries | Global queries |
| timestamp | Time-range scans | Recent-data hotspots |

---

## Pattern 3: CQRS (Command Query Responsibility Segregation)

### Problem

Read and write patterns have different optimization needs.

### Solution

```
Commands (Write) → Write Model (normalized) → Event Log
                                                  ↓
Queries (Read)  ← Read Model (denormalized)  ← Projection
```

### When to Use

- Read and write models are very different
- Need different scaling for reads vs writes
- Complex domain with event sourcing

---

## Pattern 4: Event Sourcing

### Problem

Need a complete audit trail and ability to reconstruct state.

### Solution

Store every state change as an immutable event, derive current state by replaying events.

```
Events:
1. AccountCreated { id: 1, balance: 0 }
2. MoneyDeposited { id: 1, amount: 100 }
3. MoneyWithdrawn { id: 1, amount: 30 }

Current State: { id: 1, balance: 70 }
```

### Benefits

- Complete audit trail
- Can rebuild state at any point in time
- Natural fit for event-driven architectures

---

## Pattern 5: Database per Service (Microservices)

### Problem

Shared database creates tight coupling between services.

### Solution

```
User Service → Users DB (PostgreSQL)
Order Service → Orders DB (MongoDB)
Analytics Service → Analytics DB (ClickHouse)
```

### Trade-offs

| Benefit | Cost |
|---------|------|
| Independent scaling | Cross-service queries are hard |
| Technology freedom | Distributed transactions |
| Loose coupling | Data consistency challenges |

### Cross-Service Data

- **API composition** — Query multiple services, aggregate in memory
- **Saga pattern** — Distributed transaction via choreography/orchestration
- **Event-driven sync** — Publish events, services maintain local copies

---

## Pattern 6: Saga Pattern

### Problem

Need transactions spanning multiple services (no distributed ACID).

### Choreography (Event-Based)

```
Order Service → "OrderCreated" event
  → Payment Service processes → "PaymentCompleted" event
    → Inventory Service reserves → "InventoryReserved" event
      → Shipping Service ships
```

### Orchestration (Central Coordinator)

```
Saga Orchestrator:
  1. Tell Order Service: Create order
  2. Tell Payment Service: Process payment
  3. Tell Inventory Service: Reserve stock
  4. If step 3 fails → Compensate: Refund payment, Cancel order
```

### Choreography vs Orchestration

| | Choreography | Orchestration |
|-|-------------|---------------|
| Coupling | Loose | Centralized |
| Complexity | Distributed | Centralized |
| Debugging | Harder | Easier |
| Best for | Simple flows | Complex flows |

---

## Pattern 7: Write-Ahead Log (WAL)

### When to Mention

- Explaining database durability
- Designing storage engines
- Discussing crash recovery

### How It Works

```
Write Request → Append to WAL (sequential disk write) → ACK client
                         ↓ (periodically)
                   Flush to data files (random disk writes)
```

---

## Pattern 8: Materialized Views

### Problem

Complex aggregation queries are too slow to run in real-time.

### Solution

Pre-compute and store query results. Refresh periodically or on change.

```
Source Tables:  orders, order_items, products
                         ↓
Materialized View:  daily_revenue_by_category
                    (pre-computed, indexed, fast reads)
```

### When to Use

- Dashboard/analytics queries
- Aggregations (SUM, COUNT, AVG)
- Data that changes infrequently relative to reads

---

## Pattern 9: Dual-Write Prevention

### Problem

Writing to two systems (DB + cache, or DB + search) can cause inconsistency.

### Bad: Dual Write

```
App → Write to DB ✅
    → Write to Cache ❌ (fails — now inconsistent!)
```

### Good: Transactional Outbox

```
App → Write to DB (data + outbox table) in ONE transaction
           ↓
Outbox Poller → Read outbox → Publish event → Consumer updates cache/search
```

### Alternative: Change Data Capture (CDC)

```
App → Write to DB
           ↓
CDC (Debezium) → Reads DB log → Publishes change event → Consumer updates cache/search
```
