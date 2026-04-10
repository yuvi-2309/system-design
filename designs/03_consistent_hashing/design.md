# Design: Consistent Hashing

## 1. Problem Statement

When distributing data across N servers, simple `hash(key) % N` breaks when adding/removing servers — almost ALL data needs redistribution.

### Example Problem

```
4 servers: hash(key) % 4
Add 1 server: hash(key) % 5
→ Almost every key maps to a different server
→ Massive cache misses, data migration
```

---

## 2. Consistent Hashing Solution

### Core Idea

Map both **servers** and **keys** onto a circular hash ring (0 to 2^32-1). Each key is assigned to the **first server found clockwise** on the ring.

```
        Hash Ring (0 to 2^32 - 1)
         
              0
          ╱        ╲
        S1            S2
       ╱                ╲
      K1                 K2
      |                   |
      K3                 S3
       ╲                ╱
        K4            K5
          ╲        ╱
            S4

K1, K3 → S1 (next clockwise)
K2     → S2
K4     → S4
K5     → S3
```

### When Server Is Added

```
Add S5 between S1 and S2 on ring:
  → Only keys between S1 and S5 move to S5
  → All other keys stay where they are
  → Only K/N keys remapped (K = total keys, N = total servers)
```

### When Server Is Removed

```
Remove S2:
  → Keys that were on S2 move to next server clockwise (S3)
  → All other keys stay where they are
```

---

## 3. Virtual Nodes

### Problem with Basic Consistent Hashing

Servers may not be evenly distributed on the ring → uneven load.

### Solution: Virtual Nodes

Each physical server is placed at **multiple points** on the ring.

```
Physical: Server A, Server B, Server C
Virtual:  A1, A2, A3, A4, A5  (Server A at 5 points)
          B1, B2, B3, B4, B5  (Server B at 5 points)
          C1, C2, C3, C4, C5  (Server C at 5 points)

Ring: ... A2 ... B4 ... C1 ... A5 ... B2 ... C3 ... A1 ...
```

### Benefits

- Much more even distribution
- Servers with more capacity can have more virtual nodes
- Smoother rebalancing when servers change

### How Many Virtual Nodes?

| Virtual Nodes per Server | Distribution Quality |
|--------------------------|---------------------|
| 1 | Very uneven |
| 10-50 | Reasonable |
| 100-200 | Very good (recommended) |
| 500+ | Excellent but more memory |

---

## 4. Implementation

### Data Structures

```
Hash Ring: Sorted map/tree of (hash_value → server_id)

Add server:
  for i in range(num_virtual_nodes):
    hash_val = hash(f"{server_id}:{i}")
    ring[hash_val] = server_id

Lookup key:
  hash_val = hash(key)
  server = find_next_clockwise(ring, hash_val)  # binary search on sorted keys
```

### Pseudocode

```python
import hashlib
from sortedcontainers import SortedDict

class ConsistentHash:
    def __init__(self, num_virtual_nodes=150):
        self.ring = SortedDict()      # hash → server
        self.virtual_nodes = num_virtual_nodes
    
    def add_server(self, server_id):
        for i in range(self.virtual_nodes):
            key = f"{server_id}:vn{i}"
            hash_val = self._hash(key)
            self.ring[hash_val] = server_id
    
    def remove_server(self, server_id):
        for i in range(self.virtual_nodes):
            key = f"{server_id}:vn{i}"
            hash_val = self._hash(key)
            del self.ring[hash_val]
    
    def get_server(self, data_key):
        hash_val = self._hash(data_key)
        # Find next clockwise position
        idx = self.ring.bisect_right(hash_val)
        if idx == len(self.ring):
            idx = 0  # wrap around
        return self.ring.values()[idx]
    
    def _hash(self, key):
        return int(hashlib.md5(key.encode()).hexdigest(), 16)
```

---

## 5. Use Cases

| System | How It Uses Consistent Hashing |
|--------|-------------------------------|
| **Distributed cache (Memcached)** | Route cache keys to correct server |
| **CDN** | Route content to correct edge server |
| **Database sharding** | Route queries to correct shard |
| **Cassandra** | Partition data across nodes |
| **DynamoDB** | Internal partition routing |
| **Kafka** | Consumer group partition assignment |
| **Load balancing** | Sticky routing with minimal disruption |

---

## 6. Replication with Consistent Hashing

### Approach

Store data on the first N clockwise servers (N = replication factor).

```
Replication factor = 3

Key K1 → hash(K1) → next 3 unique physical servers clockwise
         → Server A (primary), Server B (replica), Server C (replica)
```

### Handling Replicas with Virtual Nodes

Walk clockwise but skip virtual nodes of the same physical server:

```
Ring: ... A2 ... A5 ... B1 ... C3 ...
Key maps after A2 → replicas: A (primary), B (1st different), C (2nd different)
(Skip A5 since it's same physical server as A2)
```

---

## 7. Trade-Offs

| Aspect | Consistent Hashing | Simple Mod Hashing |
|--------|-------------------|-------------------|
| Add/remove server | ~K/N keys move | ~ALL keys move |
| Complexity | Medium | Simple |
| Memory | Sorted map + virtual nodes | None |
| Lookup speed | O(log N) binary search | O(1) modulo |
| Evenness | Good (with virtual nodes) | Depends on hash |

---

## 8. Real-World Systems

### Amazon Dynamo

- Uses consistent hashing with virtual nodes
- Each node responsible for a range on the ring
- Preference list: first N healthy nodes for replication

### Cassandra

- Token ring (similar to consistent hash ring)
- Each node owns a token range
- Vnodes (virtual nodes, default 256 per server)

### Memcached (Client-Side)

- Client library implements consistent hashing
- ketama algorithm (widely used)
- Client decides which server to contact
