# Load Balancing Concepts

## 1. What Is Load Balancing?

Distributing incoming network traffic across multiple servers to ensure no single server is overwhelmed, improving availability and responsiveness.

```
                    ┌── Server 1
Client → Load Balancer ── Server 2
                    └── Server 3
```

---

## 2. Types of Load Balancers

### Layer 4 (Transport Layer) Load Balancer

- Operates at **TCP/UDP** level
- Routes based on **IP address and port**
- Does NOT inspect packet content
- **Faster** — less processing overhead
- Examples: AWS NLB, HAProxy (TCP mode), Linux IPVS

```
Client → [L4 LB] → sees: src_ip:port → dst_ip:port → routes to server
```

### Layer 7 (Application Layer) Load Balancer

- Operates at **HTTP/HTTPS** level
- Routes based on **URL, headers, cookies, request body**
- Can do **content-based routing**
- **Slower** — inspects content, but more intelligent
- Examples: AWS ALB, Nginx, HAProxy (HTTP mode), Envoy

```
Client → [L7 LB] → sees: GET /api/users, Host: api.example.com → routes to User Service
                  → sees: GET /api/orders → routes to Order Service
```

### L4 vs L7 Comparison

| Feature | Layer 4 | Layer 7 |
|---------|---------|---------|
| Speed | Faster | Slower |
| Intelligence | IP/port only | URL, headers, cookies |
| SSL termination | ❌ (pass-through) | ✅ |
| Content routing | ❌ | ✅ |
| WebSocket support | ✅ (TCP passthrough) | ✅ (protocol-aware) |
| Cost | Lower | Higher |
| Use case | High throughput, TCP | HTTP routing, microservices |

---

## 3. Load Balancing Algorithms

### Static Algorithms (No server state needed)

#### Round Robin

```
Request 1 → Server A
Request 2 → Server B
Request 3 → Server C
Request 4 → Server A  (cycles back)
```

- **Pros**: Simple, equal distribution
- **Cons**: Ignores server capacity and current load
- **Use when**: All servers are identical

#### Weighted Round Robin

```
Server A (weight=5): Gets 5 out of every 8 requests
Server B (weight=2): Gets 2 out of every 8 requests
Server C (weight=1): Gets 1 out of every 8 requests
```

- **Pros**: Accounts for different server capacities
- **Cons**: Still ignores current load
- **Use when**: Servers have different hardware specs

#### IP Hash

```
hash(client_ip) % num_servers = server_index
```

- **Pros**: Same client always goes to same server (sticky sessions)
- **Cons**: Uneven distribution if IPs aren't diverse, remapping on server change
- **Use when**: Need session affinity without cookies

#### Random

```
server = servers[random.randint(0, len(servers) - 1)]
```

- **Pros**: Very simple, decent distribution at scale
- **Cons**: No fairness guarantee for small request counts

---

### Dynamic Algorithms (Use real-time server state)

#### Least Connections

```
Server A: 12 active connections ← new request goes here? NO
Server B: 3 active connections  ← YES (fewest connections)
Server C: 8 active connections
```

- **Pros**: Accounts for actual server load
- **Cons**: Doesn't consider request processing time
- **Use when**: Long-lived connections (WebSockets, database connections)

#### Weighted Least Connections

```
score = active_connections / weight
Server A (weight=5, conns=10): score = 2.0
Server B (weight=2, conns=3):  score = 1.5  ← wins (lowest)
Server C (weight=1, conns=2):  score = 2.0
```

#### Least Response Time

```
Server A: avg response 50ms, 5 active connections
Server B: avg response 20ms, 8 active connections  ← chosen
Server C: avg response 30ms, 6 active connections
```

- **Pros**: Best user experience — routes to fastest server
- **Cons**: Requires health monitoring
- **Use when**: Response time matters most

#### Resource-Based (Adaptive)

```
Agent on each server reports: CPU=30%, Memory=60%, Disk I/O=20%
Load balancer routes to server with most available resources
```

- **Pros**: Most accurate load assessment
- **Cons**: Complex, requires monitoring agents

---

### Consistent Hashing

```
        Hash Ring
      0 ────── 2^32
     /            \
    S1      S2     S3
   /          \      \
  ···         ···     ···

key → hash(key) → find next server clockwise on ring
```

- **Pros**: Minimal redistribution when servers added/removed (only K/N keys move)
- **Cons**: Can be uneven without virtual nodes
- **Use when**: Distributed caches, databases, sharding
- **Virtual nodes**: Each server placed multiple times on ring for better distribution

---

## 4. Health Checks

### How Load Balancers Know Servers Are Alive

#### Passive Health Checks

- Monitor actual traffic
- If a server returns 5xx errors or times out → mark unhealthy

#### Active Health Checks

```
LB → every 10s → GET /health → Server
                             → 200 OK = healthy
                             → timeout/error = unhealthy
```

| Parameter | Typical Value |
|-----------|---------------|
| Check interval | 5-30 seconds |
| Failure threshold | 2-3 consecutive failures |
| Recovery threshold | 2-3 consecutive successes |
| Timeout | 2-5 seconds |

### Health Check Endpoint

```
GET /health → 200 OK
{
  "status": "healthy",
  "uptime": "72h",
  "db": "connected",
  "cache": "connected"
}
```

---

## 5. SSL/TLS Termination

### What It Is

Load balancer handles SSL/TLS encryption/decryption so backend servers don't have to.

```
Client ──HTTPS──> [Load Balancer] ──HTTP──> Backend Servers
        (encrypted)  (terminates SSL)  (unencrypted, faster)
```

### Benefits

- Backend servers freed from crypto overhead
- Single place to manage certificates
- Easier certificate rotation

### SSL Passthrough

LB forwards encrypted traffic directly — backend handles SSL.

```
Client ──HTTPS──> [Load Balancer] ──HTTPS──> Backend
        (LB doesn't decrypt — just routes)
```

- Use when: Backend must see the SSL certificate (e.g., mutual TLS)

---

## 6. Session Persistence (Sticky Sessions)

### Problem

Stateful sessions break if subsequent requests go to different servers.

### Solutions

| Method | How It Works | Pros | Cons |
|--------|-------------|------|------|
| **Cookie-based** | LB injects cookie with server ID | Reliable | Cookie overhead |
| **IP-based** | Route by client IP hash | No cookies needed | Shared IPs break it |
| **External session store** | Store sessions in Redis | Truly stateless | Extra dependency |

### Recommendation

Prefer **stateless architecture + external session store (Redis)** over sticky sessions.

---

## 7. Global Server Load Balancing (GSLB)

### Multi-Region Load Balancing

```
User (India)  → DNS → datacenter-mumbai.example.com → [Regional LB] → Servers
User (US)     → DNS → datacenter-virginia.example.com → [Regional LB] → Servers
User (Europe) → DNS → datacenter-frankfurt.example.com → [Regional LB] → Servers
```

### Routing Strategies

| Strategy | How | Use Case |
|----------|-----|----------|
| **Geo-based** | Route to nearest datacenter | Minimize latency |
| **Latency-based** | Route to healthiest/fastest DC | Best performance |
| **Failover** | Route to backup DC if primary fails | Disaster recovery |
| **Weighted** | Split traffic between DCs (90/10) | Canary deployments |

---

## 8. High Availability of Load Balancers

### Active-Passive

```
[Active LB] ←── Heartbeat ──→ [Passive LB]
     ↓                              ↓
  Serves traffic              Standby (takes over on failure)
```

- Uses VRRP (Virtual Router Redundancy Protocol)
- Floating IP switches on failover

### Active-Active

```
[LB 1] ← DNS round robin → [LB 2]
  ↓                            ↓
Servers                     Servers
```

- Both LBs serve traffic
- Better resource utilization
- DNS or anycast distributes between them

---

## 9. Common Load Balancer Software/Services

| Tool | Type | Layer | Managed |
|------|------|-------|---------|
| **AWS ALB** | Software | L7 | ✅ |
| **AWS NLB** | Software | L4 | ✅ |
| **Nginx** | Software | L7 (also L4) | ❌ |
| **HAProxy** | Software | L4 & L7 | ❌ |
| **Envoy** | Software | L7 | ❌ |
| **F5 BIG-IP** | Hardware/Software | L4 & L7 | ❌ |
| **GCP Cloud LB** | Software | L4 & L7 | ✅ |
| **Azure LB** | Software | L4 & L7 | ✅ |

---

## 10. Reverse Proxy vs Load Balancer

| Feature | Reverse Proxy | Load Balancer |
|---------|--------------|---------------|
| Primary job | Shield backend servers | Distribute traffic |
| Can load balance? | ✅ (often does) | ✅ |
| SSL termination | ✅ | ✅ |
| Caching | ✅ | Sometimes |
| Compression | ✅ | Sometimes |
| Single backend? | ✅ (still useful) | ❌ (needs multiple) |

**In practice**: Nginx and HAProxy serve as BOTH reverse proxies and load balancers.
