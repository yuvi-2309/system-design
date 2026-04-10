# Consistency & Availability Cheatsheet

## CAP Quick Reference

```
Partition happens (always assume yes in distributed systems):
  → Need consistency? → CP (block requests)
  → Need availability? → AP (serve stale data)
```

## Consistency Models (Weakest → Strongest)

```
Eventual → Causal → Read-Your-Writes → Monotonic → Strong
```

## Quorum Formula

```
N = replicas, W = write quorum, R = read quorum
Strong consistency: W + R > N
Example: N=3, W=2, R=2 → 4 > 3 ✅
```

## Availability Math

| Nines | Availability | Downtime/Year |
|-------|-------------|---------------|
| 3 | 99.9% | 8.77 hrs |
| 4 | 99.99% | 52.6 min |
| 5 | 99.999% | 5.26 min |

## Consensus

- **Raft**: Leader election + log replication (etcd, Consul)
- **Paxos**: Theoretical foundation (ZooKeeper variant)
- **ZAB**: ZooKeeper Atomic Broadcast

## Distributed Transactions

| Approach | Consistency | Performance |
|----------|------------|-------------|
| 2PC | Strong | Slow, blocking |
| Saga | Eventual | Good |
| TCC | Strong | Medium |
| Eventual | Eventual | Fast |

## Conflict Resolution

- **LWW**: Timestamp wins (simple, lossy)
- **CRDTs**: Auto-merge (counters, sets)
- **App-level**: Business logic resolves
- **Manual**: User decides (like Git)

## High Availability Checklist

- ✅ No single point of failure
- ✅ Redundancy at every layer
- ✅ Automatic failover
- ✅ Health checks
- ✅ Graceful degradation
- ✅ Multi-region (for 4+ nines)

## Resilience Patterns

| Pattern | Purpose |
|---------|---------|
| Circuit Breaker | Stop calling failing services |
| Bulkhead | Isolate failures |
| Retry + Backoff | Handle transient failures |
| Timeout | Don't wait forever |
| Fallback | Default response on failure |
| Idempotency | Safe retries |

## Interview Keywords

- "**Quorum reads/writes** for tunable consistency"
- "**Raft consensus** for leader election"
- "**Saga pattern** instead of 2PC for distributed transactions"
- "**Circuit breaker** to prevent cascade failures"
- "**Idempotency keys** for safe retries"
- "**Graceful degradation** — serve cached/default data on failures"
- "**99.99% SLA** with multi-AZ deployment"
