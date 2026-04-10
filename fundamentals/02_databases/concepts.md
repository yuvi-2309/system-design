# Database Concepts

## 1. SQL vs NoSQL

### SQL (Relational Databases)

- **Structure**: Tables with rows and columns, fixed schema
- **Relationships**: Foreign keys, JOINs
- **ACID compliant**: Strong consistency guarantees
- **Examples**: PostgreSQL, MySQL, Oracle, SQL Server

### NoSQL Databases (4 Types)

| Type | Structure | Best For | Examples |
|------|-----------|----------|----------|
| **Key-Value** | Key → Value (blob) | Caching, sessions, config | Redis, DynamoDB, Memcached |
| **Document** | Key → JSON/BSON document | Flexible schemas, catalogs | MongoDB, CouchDB, Firestore |
| **Wide-Column** | Row key → Column families | Time-series, IoT, analytics | Cassandra, HBase, BigTable |
| **Graph** | Nodes + Edges | Social networks, recommendations | Neo4j, Amazon Neptune |

### When to Choose What

| Choose SQL When | Choose NoSQL When |
|-----------------|-------------------|
| Strong consistency needed | Flexible/evolving schema |
| Complex queries/JOINs | High write throughput |
| ACID transactions | Horizontal scaling priority |
| Relational data model | Simple key-based access |
| Financial/banking data | Large-scale distributed data |

---

## 2. ACID Properties

| Property | Meaning | Example |
|----------|---------|---------|
| **Atomicity** | All or nothing — transaction fully completes or fully rolls back | Transfer $100: debit AND credit both succeed or neither does |
| **Consistency** | Database moves from one valid state to another | Balance can't go negative if constraint exists |
| **Isolation** | Concurrent transactions don't interfere | Two transfers from same account don't overdraft |
| **Durability** | Committed data survives crashes | Data written to disk/WAL before confirming |

### Isolation Levels (Weakest → Strongest)

| Level | Dirty Read | Non-Repeatable Read | Phantom Read | Performance |
|-------|-----------|---------------------|-------------|-------------|
| Read Uncommitted | ✅ | ✅ | ✅ | Fastest |
| Read Committed | ❌ | ✅ | ✅ | Fast |
| Repeatable Read | ❌ | ❌ | ✅ | Medium |
| Serializable | ❌ | ❌ | ❌ | Slowest |

---

## 3. CAP Theorem

In a distributed system, you can only guarantee **two of three**:

```
        Consistency
           /\
          /  \
         /    \
        / Pick \
       /  Two   \
      /          \
Availability ── Partition Tolerance
```

| Property | Meaning |
|----------|---------|
| **Consistency (C)** | Every read receives the most recent write |
| **Availability (A)** | Every request receives a response (not error) |
| **Partition Tolerance (P)** | System works despite network partitions |

### Reality

- **Network partitions WILL happen** → You must choose P
- So the real choice is: **CP** or **AP**

| Category | Behavior During Partition | Examples |
|----------|--------------------------|----------|
| **CP** | Rejects requests to stay consistent | MongoDB, HBase, Redis (cluster) |
| **AP** | Serves potentially stale data | Cassandra, DynamoDB, CouchDB |
| **CA** | Not possible in distributed systems | Single-node RDBMS (PostgreSQL) |

### PACELC Theorem (Extension)
>
> If **Partition** → choose **Availability** or **Consistency**
> **Else** (no partition) → choose **Latency** or **Consistency**

Example: DynamoDB is **PA/EL** — during partition chooses availability, else chooses low latency.

---

## 4. Indexing

### What Is an Index?

A data structure that speeds up reads at the cost of slower writes and extra storage.

### Types of Indexes

| Type | Description | Use Case |
|------|-------------|----------|
| **B-Tree** | Balanced tree, sorted data | Range queries, most RDBMS default |
| **Hash** | Hash table lookup | Exact match only |
| **Composite** | Index on multiple columns | `WHERE col1 = x AND col2 = y` |
| **Covering** | Index contains all query columns | Avoids table lookup entirely |
| **Full-text** | Inverted index on text | Search functionality |

### B-Tree Index Internals

```
              [50]
            /      \
        [20,30]    [70,80]
       / |  \     / |  \
   [10] [25] [35] [60] [75] [90]  ← Leaf nodes (actual data pointers)
```

- **O(log n)** lookups
- Leaf nodes are linked → efficient range scans

### Index Trade-offs

| Benefit | Cost |
|---------|------|
| Faster reads (SELECT) | Slower writes (INSERT/UPDATE/DELETE) |
| Efficient sorting | Extra storage space |
| Faster JOINs | Index maintenance overhead |

---

## 5. Sharding (Horizontal Partitioning)

### What It Is

Split a large table across multiple database servers (shards), each holding a subset of data.

### Sharding Strategies

#### Key-Based (Hash) Sharding

```
shard_id = hash(user_id) % num_shards
```

- **Pros**: Even distribution
- **Cons**: Resharding is painful (see: consistent hashing)

#### Range-Based Sharding

```
Shard 1: user_id 1-1M
Shard 2: user_id 1M-2M
Shard 3: user_id 2M-3M
```

- **Pros**: Range queries are efficient
- **Cons**: Hotspots if data isn't uniform

#### Directory-Based Sharding

```
Lookup Table:  user_id → shard_id
               user_123 → shard_2
               user_456 → shard_1
```

- **Pros**: Flexible mapping
- **Cons**: Lookup table is a single point of failure

### Sharding Challenges

| Challenge | Description |
|-----------|-------------|
| **Cross-shard queries** | JOINs across shards are expensive/impossible |
| **Resharding** | Adding shards requires data redistribution |
| **Hotspots** | Uneven data distribution (celebrity users) |
| **Referential integrity** | Foreign keys don't work across shards |
| **Transaction support** | Distributed transactions are complex (2PC) |

---

## 6. Replication

### Why Replicate?

- **High availability** — If primary fails, replica takes over
- **Read scaling** — Distribute read load
- **Geographic distribution** — Data closer to users

### Replication Strategies

#### Single-Leader (Master-Slave)

```
Writes → [Primary/Leader] → replicates → [Replica 1] ← Reads
                           → replicates → [Replica 2] ← Reads
```

- One node accepts writes
- Replicas serve reads
- Common: PostgreSQL, MySQL

#### Multi-Leader

```
[Leader A] ←→ [Leader B] ←→ [Leader C]
    ↓              ↓              ↓
[Replica A]   [Replica B]   [Replica C]
```

- Multiple nodes accept writes
- Conflict resolution needed
- Use case: Multi-datacenter

#### Leaderless

```
Client writes to → [Node 1] ✅
                → [Node 2] ✅
                → [Node 3] ❌ (quorum: 2/3 = OK)
```

- Client writes to multiple nodes
- Quorum: W + R > N for consistency
- Example: Cassandra, DynamoDB

### Synchronous vs Asynchronous Replication

| Type | Behavior | Trade-off |
|------|----------|-----------|
| **Synchronous** | Wait for replica ACK before confirming | Strong consistency, higher latency |
| **Asynchronous** | Confirm immediately, replicate in background | Lower latency, potential data loss |
| **Semi-synchronous** | Wait for 1 replica, rest async | Balance of both |

---

## 7. Partitioning

### Horizontal Partitioning (Sharding)

Split rows across multiple tables/servers.

```
Users table → Users_A-M (server 1), Users_N-Z (server 2)
```

### Vertical Partitioning

Split columns across different tables/servers.

```
Users table → Users_core (id, name, email)  — Server 1
            → Users_profile (id, avatar, bio) — Server 2
```

### Functional Partitioning

Split by feature/function into separate databases.

```
User data → Users DB
Order data → Orders DB
Analytics → Analytics DB
```

---

## 8. Database Scaling Patterns

### Read Replicas

```
App → [Primary] ← writes
    → [Replica 1] ← reads
    → [Replica 2] ← reads
```

### Command Query Responsibility Segregation (CQRS)

```
Write Model (normalized) → Event → Read Model (denormalized)
Commands → Write DB                Queries → Read DB
```

- Separate write and read models
- Read model optimized for query patterns
- Often paired with Event Sourcing

### Connection Pooling

- Reuse database connections
- PgBouncer (PostgreSQL), ProxySQL (MySQL)
- Reduces connection overhead

---

## 9. SQL Concepts for Design Interviews

### Normalization vs Denormalization

| | Normalization | Denormalization |
|-|---------------|-----------------|
| Redundancy | Minimal | Intentional |
| Writes | Simpler | More complex |
| Reads | May need JOINs | Single table scan |
| Consistency | Easier | Harder |
| Use case | OLTP (transactions) | OLAP (analytics), read-heavy |

### Write-Ahead Log (WAL)

- Write changes to a log BEFORE writing to data files
- Ensures durability — can replay log after crash
- Used by PostgreSQL, MySQL (InnoDB), SQLite

### Change Data Capture (CDC)

- Capture row-level changes (INSERT, UPDATE, DELETE) from DB
- Stream changes to other systems (search index, cache, analytics)
- Tools: Debezium, AWS DMS
