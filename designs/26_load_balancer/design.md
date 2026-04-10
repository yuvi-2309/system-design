# Design: Load Balancer

## 1. Requirements

### Functional

- Distribute incoming traffic across multiple backend servers
- Health checking (remove unhealthy servers)
- Support multiple balancing algorithms
- SSL/TLS termination
- Session affinity (sticky sessions) when needed
- Connection draining (graceful shutdown)

### Non-Functional

- **Ultra-low latency**: < 1ms added overhead
- **High throughput**: Millions of connections/sec
- **High availability**: 99.999% (single point of failure is unacceptable)
- **Scalability**: Handle traffic growth without redesign
- **Zero downtime**: Config changes and server additions without drops

---

## 2. Estimation

```
Requests/sec: 1M
Avg request size: 5 KB
Bandwidth: 1M × 5 KB = 5 GB/s
Concurrent connections: 500,000
Backend servers: 1,000 across 10 services
Health checks: 1000 servers × 1 check/5sec = 200 checks/sec
```

---

## 3. Types of Load Balancers

### Layer 4 (Transport — TCP/UDP)

```
Operates on IP + Port
  - Doesn't inspect HTTP content
  - Forwards TCP connections / UDP datagrams
  - Very fast (hardware or kernel-level)
  
Techniques:
  NAT (Network Address Translation):
    Client → LB_IP:80 → rewrite dest to Server_IP:80
    Response: Server → LB → rewrite source to LB_IP → Client
  
  DSR (Direct Server Return):
    Client → LB → Server (LB only handles inbound)
    Server responds directly to client (bypasses LB)
    Higher throughput: LB only sees half the traffic
  
  IP Tunneling (IPIP):
    LB encapsulates packet → sends to server
    Server decapsulates → responds directly to client

Examples: HAProxy (L4 mode), AWS NLB, LVS
```

### Layer 7 (Application — HTTP/HTTPS)

```
Inspects HTTP headers, URL, cookies
  - Content-based routing
  - SSL termination
  - Request modification (add headers, rewrite URLs)
  - Caching, compression
  
Routing rules:
  /api/*        → API server pool
  /static/*     → CDN or static server pool
  /ws/*         → WebSocket server pool
  Host: api.example.com → API pool
  Host: web.example.com → Web pool

Examples: NGINX, HAProxy (L7 mode), AWS ALB, Envoy
```

---

## 4. Deep Dive

### Load Balancing Algorithms

```
Static (don't consider server state):

  Round Robin:
    servers = [S1, S2, S3]
    next = servers[counter++ % len(servers)]
    Simple, equal distribution
  
  Weighted Round Robin:
    S1 (weight=5), S2 (weight=3), S3 (weight=2)
    S1 gets 50%, S2 gets 30%, S3 gets 20%
    For heterogeneous server capacities
  
  IP Hash:
    server = hash(client_ip) % num_servers
    Same client always hits same server (natural stickiness)

Dynamic (consider server state):

  Least Connections:
    Pick server with fewest active connections
    Good for long-lived connections (WebSocket, DB)
  
  Weighted Least Connections:
    min(active_connections / weight)
    Combines capacity awareness with current load
  
  Least Response Time:
    Pick server with lowest avg response time
    + fewest active connections (tie-breaker)
    Adapts to server performance in real-time

  Resource-Based (Adaptive):
    Agent on each server reports CPU, memory, queue depth
    LB picks server with most available resources
```

### Consistent Hashing

```
Problem: IP hash with % breaks when servers added/removed
  (All mappings change → cache invalidation storm)

Solution: Hash ring with virtual nodes
  - Hash each server to multiple points on ring
  - Hash request key → walk clockwise to first server
  - Adding/removing server only affects neighbors

Virtual nodes per server: 100-200
  Ensures even distribution despite server count changes

Use cases:
  - Cache affinity (same user → same server → warm cache)
  - Stateful services (session stored on specific server)
```

### Health Checks

```
Active health checks (LB → Server):
  HTTP: GET /health → expect 200 OK
  TCP: Connect to port → expect connection accepted
  Custom: Check specific endpoint (DB connectivity, disk space)
  
  Interval: every 5 seconds
  Timeout: 3 seconds
  Unhealthy threshold: 3 consecutive failures → remove from pool
  Healthy threshold: 2 consecutive successes → add back
  
Passive health checks:
  Monitor actual traffic responses
  If error rate > threshold → mark unhealthy
  Detects issues L7 health check might miss
```

### SSL/TLS Termination

```
Client ──HTTPS──▶ Load Balancer ──HTTP──▶ Backend Server

Benefits:
  - Backend servers don't handle encryption (CPU savings)
  - Certificate management in one place
  - LB can inspect HTTP content for L7 routing

SSL offloading:
  LB handles TLS handshake and encryption/decryption
  Backend traffic is plaintext (internal network)
  
SSL passthrough:
  LB forwards encrypted traffic without decryption
  For end-to-end encryption requirements
  
SSL bridging:
  LB decrypts → inspects → re-encrypts → sends to backend
  Full L7 features + encrypted backend communication
```

### High Availability

```
Problem: LB is a single point of failure

Solution: Active-Passive (failover)
  ┌────────┐          ┌────────┐
  │ LB     │ ←VRRP→  │ LB     │
  │ Active │  /keepalived  │ Passive│
  └───┬────┘          └───┬────┘
      │                    │
  (serves traffic)    (standby, monitors active)
  
  Virtual IP (VIP): Shared IP between active and passive
  Active fails → Passive takes VIP → becomes active
  Failover time: 1-3 seconds

Solution: Active-Active
  Both LBs serve traffic simultaneously
  DNS returns both LB IPs (or ECMP routing)
  Higher throughput, no wasted standby capacity
  
  Global: DNS-based (GSLB)
    → Route to nearest data center's LB
    → Health-aware DNS (remove unhealthy DC)
```

### Connection Draining

```
Server being removed from pool:

1. Stop sending NEW connections to server
2. Let EXISTING connections finish (drain timeout: 30-300s)
3. After timeout or all connections close → remove server
4. Safe for deployments and maintenance

Without draining:
  Kill server → active requests fail → user errors
```

### Rate Limiting at LB

```
Per-client rate limiting:
  Token bucket per client IP or API key
  
  Sliding window at LB:
    Allow 100 requests/sec per IP
    429 Too Many Requests if exceeded
    
  Can use shared state (Redis) across LB instances
  Or approximate per-LB (each LB allows 100/N per IP)
```

---

## 5. Software Load Balancers

```
NGINX:
  - L7 (HTTP, WebSocket, gRPC)
  - Reverse proxy, caching, SSL termination
  - Event-driven, non-blocking (handles 10K+ connections)
  - Config: upstream blocks, location routing

HAProxy:
  - L4 and L7
  - TCP and HTTP load balancing
  - Health checks, connection draining
  - Very high performance, used at large scale

Envoy:
  - Modern L7 proxy (service mesh sidecar)
  - gRPC-native, HTTP/2, observability
  - Dynamic configuration via xDS API
  - Circuit breaking, retries, outlier detection

Cloud:
  AWS ALB (L7), NLB (L4), GLB (gateway)
  GCP: Cloud Load Balancing (global, L4/L7)
  Azure: Azure Load Balancer (L4), App Gateway (L7)
```

---

## 6. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| L4 vs L7 | L7 for most apps | Content routing, SSL termination |
| Algorithm | Least connections (default) | Adapts to varying request costs |
| HA | Active-Active with GSLB | No wasted capacity, global reach |
| Health check | Active + Passive | Catch all failure modes |
| SSL | Termination at LB | Simplified cert management, lower backend CPU |
| Stickiness | Consistent hashing (when needed) | Cache affinity without rigid pinning |
