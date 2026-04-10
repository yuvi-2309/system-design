# Load Balancing Patterns

## Pattern 1: Single LB with Health Checks

### Architecture

```
Client → [Load Balancer] → Server 1 (healthy ✅)
                         → Server 2 (healthy ✅)
                         → Server 3 (unhealthy ❌) — removed from pool
```

### When to Use

- Simple web applications
- Small to medium traffic
- Single region/datacenter

---

## Pattern 2: Tiered Load Balancing

### Architecture

```
Client → [DNS] → [L4 Load Balancer (NLB)] → [L7 Load Balancer (Nginx/ALB)]
                                                  ├── Service A
                                                  ├── Service B
                                                  └── Service C
```

### Why Two Tiers?

- L4 handles raw TCP efficiently (high throughput)
- L7 does content-based routing (smart routing)
- L4 protects L7 from DDoS/overload

### When to Use

- High-traffic systems
- Microservice architectures
- Need both efficiency and smart routing

---

## Pattern 3: Global + Regional Load Balancing

### Architecture

```
User → DNS (GeoDNS) → Nearest Region
                      ├── US-East → [Regional LB] → Servers
                      ├── EU-West → [Regional LB] → Servers
                      └── AP-South → [Regional LB] → Servers
```

### DNS Load Balancing

- Return different IPs based on client location
- Coarse-grained (no health checks in DNS itself)
- Combine with regional LBs for fine-grained routing

### When to Use

- Global user base
- Low-latency requirements
- Disaster recovery across regions

---

## Pattern 4: Service Mesh Load Balancing

### Architecture

```
[Service A + Sidecar] → Sidecar routes to → [Service B Instance 1]
                                           → [Service B Instance 2]
                                           → [Service B Instance 3]
```

### How It Works

- Each service has a sidecar proxy (Envoy)
- Sidecar handles load balancing, retries, circuit breaking
- Control plane (Istio) configures all sidecars

### Benefits

- No central LB bottleneck
- Decentralized, per-service routing
- Advanced traffic management (canary, A/B, fault injection)

---

## Pattern 5: Consistent Hashing for Stateful Routing

### Problem

Cache or stateful services need same key to go to same server.

### Solution: Consistent Hash Ring

```
Hash Ring (0 to 2^32-1):

Position:  0 ──── S1 ──── S2 ──── S3 ──── 2^32
Key "abc": hash("abc") = 42000 → next server clockwise = S2
```

### Virtual Nodes

```
Physical servers: A, B, C
Virtual nodes: A1, A2, A3, B1, B2, B3, C1, C2, C3
→ More evenly distributed on the ring
```

### When to Use

- Distributed caches (Redis Cluster, Memcached)
- Database sharding
- CDN routing
- Any system where you need minimal rebalancing on scale events

---

## Pattern 6: Blue-Green / Canary Deployment via LB

### Blue-Green

```
[LB] → 100% Blue (current version)
       0% Green (new version)

After testing:
[LB] → 0% Blue
       100% Green (switch all traffic)
```

### Canary

```
[LB] → 95% Stable version
       5% Canary version (new)

Monitor metrics... if healthy:
[LB] → 75% Stable
       25% Canary

... gradually increase until 100% canary
```

### When to Use

- Zero-downtime deployments
- Risk mitigation for new releases
- A/B testing

---

## Pattern 7: Rate Limiting at LB Layer

### Architecture

```
Client → [Load Balancer / API Gateway]
           ├── Rate limit check (Redis counter)
           │   ├── Under limit → forward to backend
           │   └── Over limit → 429 Too Many Requests
           └── Route to server
```

### Common Algorithms (brief)

- **Token Bucket**: Tokens refill at fixed rate, request consumes a token
- **Sliding Window**: Count requests in rolling time window
- **Fixed Window**: Count requests per fixed interval

---

## Pattern 8: Connection Draining (Graceful Shutdown)

### Problem

Server being removed still has active connections.

### Solution

```
1. Mark server as "draining" (stop sending NEW requests)
2. Allow existing connections to complete (up to timeout)
3. After timeout or all connections done → remove server
```

### When It Matters

- Rolling deployments
- Auto-scaling (scale-in events)
- Server maintenance

---

## Pattern 9: Failover Patterns

### Active-Passive Failover

```
Normal:     Client → LB-Primary → Servers
                     LB-Standby (idle)

Failure:    Client → LB-Standby → Servers (automatic failover)
                     LB-Primary (down)
```

- VRRP / floating IP
- Only one LB active at a time
- Wasted standby resource

### Active-Active Failover

```
Normal:     Client → LB-1 → Servers
            Client → LB-2 → Servers

Failure:    Client → LB-2 → Servers (LB-1 traffic redistributed)
```

- Both LBs active, share load
- Better resource utilization
- More complex to configure

---

## Pattern 10: Auto-Scaling Integration

### Architecture

```
[Load Balancer] → [Auto-Scaling Group]
                   ├── Server 1
                   ├── Server 2
                   ├── Server 3
                   └── Server 4 (just launched)

Metrics → CloudWatch → Scale-Out Trigger (CPU > 70%)
                     → Scale-In Trigger (CPU < 30%)
```

### Key Parameters

| Parameter | Description |
|-----------|-------------|
| Min instances | Never go below this |
| Max instances | Cost ceiling |
| Target metric | CPU, memory, request count, custom |
| Cool-down period | Wait before next scaling action |
| Health check grace | Wait before checking new instance health |
