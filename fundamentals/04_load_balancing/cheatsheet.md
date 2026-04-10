# Load Balancing Cheatsheet

## L4 vs L7

| | L4 (Transport) | L7 (Application) |
|-|----------------|-------------------|
| Inspects | IP + Port | URL, headers, cookies |
| Speed | Faster | Slower |
| Routing | Connection-based | Content-based |
| Use | High throughput | Microservices, HTTP |
| Example | AWS NLB | AWS ALB, Nginx |

## Algorithm Quick Pick

| Scenario | Algorithm |
|----------|-----------|
| All servers identical | Round Robin |
| Different server sizes | Weighted Round Robin |
| Long-lived connections | Least Connections |
| Need session stickiness | IP Hash / Cookie-based |
| Distributed cache routing | Consistent Hashing |
| Lowest latency needed | Least Response Time |

## Algorithm Summary

| Algorithm | Type | Stateful | Fair |
|-----------|------|----------|------|
| Round Robin | Static | No | Equal |
| Weighted Round Robin | Static | No | Proportional |
| Random | Static | No | Statistical |
| IP Hash | Static | Sticky | Variable |
| Least Connections | Dynamic | Yes | Load-based |
| Least Response Time | Dynamic | Yes | Perf-based |
| Consistent Hashing | Static | Sticky | Ring-based |

## Consistent Hashing

```
Add virtual nodes for each server on hash ring
Key → hash(key) → find next node clockwise
Adding/removing server → only ~K/N keys move (not all)
```

## Health Checks

- **Active**: LB pings `/health` every 10-30s
- **Passive**: LB monitors real traffic for errors
- **Unhealthy**: 2-3 consecutive failures
- **Recovery**: 2-3 consecutive successes

## High Availability

- **Active-Passive**: Standby takes over via VRRP / floating IP
- **Active-Active**: Both serve traffic, DNS/anycast distributes

## SSL Termination

```
Client ──HTTPS──> LB ──HTTP──> Backend (faster, simpler)
```

## Session Persistence

| Method | How |
|--------|-----|
| Cookie | LB sets server-ID cookie |
| IP Hash | hash(client_ip) → server |
| Redis | External session store (recommended) |

## Deployment Strategies via LB

- **Blue-Green**: Switch 100% traffic between two environments
- **Canary**: Gradually shift traffic to new version (5% → 25% → 100%)
- **Connection Draining**: Let active connections finish before removing server

## Interview Keywords

- "**L7 ALB** for content-based routing to microservices"
- "**L4 NLB** in front for high-throughput TCP traffic"
- "**Consistent hashing** for cache/DB shard routing"
- "**Least connections** algorithm for long-lived connections"
- "**Active-passive** LB pair for high availability"
- "**Auto-scaling group** behind the load balancer"
- "**Health checks** every 10s, 3 failures to mark unhealthy"
