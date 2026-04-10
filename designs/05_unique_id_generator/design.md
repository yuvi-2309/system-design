# Design: Unique ID Generator

## 1. Requirements

### Functional

- Generate unique IDs across distributed servers
- IDs must be unique (no duplicates ever)
- IDs should be sortable by time (roughly)
- IDs should be numeric (64-bit)

### Non-Functional

- **Low latency**: < 1ms per ID generation
- **High availability**: Must never be a bottleneck
- **Scalability**: Generate 10,000+ IDs per second per node
- **No coordination**: Minimal inter-server communication

---

## 2. Approaches

### Approach 1: UUID (128-bit)

```
UUID v4: 550e8400-e29b-41d4-a716-446655440000
         (128 bits, randomly generated)
```

| Pros | Cons |
|------|------|
| Simple, no coordination | 128 bits (too long for DB index) |
| Every server can generate | Not sortable by time |
| Zero collision probability | Poor index performance (random) |

**Verdict**: Use when you don't need sortability or compact IDs.

### Approach 2: Database Auto-Increment

```
Server 1: INSERT → id = 1, 2, 3, 4, ...
```

| Pros | Cons |
|------|------|
| Simple, sequential | Single point of failure |
| Naturally sorted | Not scalable (one DB) |
| Compact | Network hop for each ID |

**Multi-DB approach**:

```
DB 1: 1, 3, 5, 7, ...  (increment by 2, start at 1)
DB 2: 2, 4, 6, 8, ...  (increment by 2, start at 2)
```

- Hard to add new DBs later
- Doesn't guarantee time-sortability across DBs

### Approach 3: Ticket Server (Flickr)

```
Dedicated server(s) with auto-increment:
App → Ticket Server → returns next ID

For HA: Two ticket servers
  Server A: 1, 3, 5, 7, ...
  Server B: 2, 4, 6, 8, ...
```

| Pros | Cons |
|------|------|
| Simple numeric IDs | Single point of failure (or complexity for HA) |
| Centralized uniqueness | Network latency for each ID |

### Approach 4: Snowflake ID (Twitter) — RECOMMENDED

```
64-bit ID structure:

| 1 bit  | 41 bits      | 5 bits    | 5 bits     | 12 bits      |
| unused | timestamp    | datacenter| machine_id | sequence_num |
|        | (ms since    | (0-31)   | (0-31)     | (0-4095)    |
|        |  epoch)      |           |            |              |

Total: 1 + 41 + 5 + 5 + 12 = 64 bits
```

#### How It Works

```
1. Timestamp: milliseconds since custom epoch (e.g., Jan 1, 2020)
   41 bits → 2^41 ms → ~69 years from epoch

2. Datacenter ID: 5 bits → 32 datacenters

3. Machine ID: 5 bits → 32 machines per DC

4. Sequence: 12 bits → 4096 IDs per millisecond per machine
   If more than 4096 in same ms → wait until next ms
```

#### Throughput

```
Per machine: 4096 IDs/ms = 4,096,000 IDs/second
Per datacenter (32 machines): 131 million IDs/second
Total (32 DCs): 4.2 billion IDs/second
```

| Pros | Cons |
|------|------|
| 64-bit (compact) | Clock synchronization needed |
| Time-sortable | Datacenter/machine IDs must be configured |
| No coordination | IDs not sequential (but roughly ordered) |
| Highly scalable | |

### Approach 5: ULID (Universally Unique Lexicographically Sortable ID)

```
128-bit: 48-bit timestamp (ms) + 80-bit random
Encoding: Crockford Base32
Example: 01ARZ3NDEKTSV4RRFFQ69G5FAV

Time-sortable + URL-safe + monotonic within same ms
```

---

## 3. Snowflake Deep Dive

### Implementation

```python
import time

class SnowflakeGenerator:
    EPOCH = 1577836800000  # Jan 1, 2020 in ms
    
    DATACENTER_BITS = 5
    MACHINE_BITS = 5
    SEQUENCE_BITS = 12
    
    MAX_DATACENTER = (1 << DATACENTER_BITS) - 1   # 31
    MAX_MACHINE = (1 << MACHINE_BITS) - 1           # 31
    MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1         # 4095
    
    def __init__(self, datacenter_id, machine_id):
        self.datacenter_id = datacenter_id
        self.machine_id = machine_id
        self.sequence = 0
        self.last_timestamp = -1
    
    def generate(self):
        timestamp = int(time.time() * 1000) - self.EPOCH
        
        if timestamp == self.last_timestamp:
            self.sequence = (self.sequence + 1) & self.MAX_SEQUENCE
            if self.sequence == 0:
                # Wait for next millisecond
                while timestamp <= self.last_timestamp:
                    timestamp = int(time.time() * 1000) - self.EPOCH
        else:
            self.sequence = 0
        
        self.last_timestamp = timestamp
        
        return (
            (timestamp << 22) |
            (self.datacenter_id << 17) |
            (self.machine_id << 12) |
            self.sequence
        )
```

### Clock Synchronization

- Use NTP (Network Time Protocol)
- If clock goes backward → wait until it catches up or reject
- Monitor clock drift across servers

### Machine ID Assignment

| Method | How |
|--------|-----|
| Config file | Manually assign (simple) |
| ZooKeeper | Register and get unique ID |
| Database | Claim unique ID from table |
| Cloud metadata | Use instance ID % 32 |

---

## 4. Comparison Table

| Approach | Bits | Sorted | Coordination | Throughput |
|----------|------|--------|-------------|-----------|
| UUID v4 | 128 | ❌ | None | Unlimited |
| DB Auto-Inc | 64 | ✅ | Central DB | Limited |
| Ticket Server | 64 | ✅ | Central server | Medium |
| **Snowflake** | **64** | **~✅** | **None (clock)** | **4M/s/machine** |
| ULID | 128 | ✅ | None | Unlimited |

---

## 5. Trade-Offs

| Decision | Snowflake | Alternative |
|----------|-----------|-------------|
| Size | 64-bit (compact) | UUID 128-bit (simpler) |
| Sorting | Roughly time-sorted | Auto-increment (exact) |
| Coordination | Clock sync (NTP) | Central DB (bottleneck) |
| Complexity | Medium | Low (UUID) to High (Ticket server HA) |

**Recommendation**: Snowflake for most distributed systems. UUID if simplicity > compactness.
