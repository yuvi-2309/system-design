# Design: Metrics & Logging System

## 1. Requirements

### Functional

- Collect metrics from thousands of services (CPU, memory, request count, latency)
- Collect logs from all services
- Query metrics over time ranges (dashboards, graphs)
- Alerting on thresholds and anomalies
- Log search (full-text)

### Non-Functional

- **Write-heavy**: Millions of data points/sec
- **Scale**: 10K services, 1M+ metrics, 100 TB logs/day
- **Low query latency**: Dashboard loads in < 2 seconds
- **Retention**: Raw metrics (30 days), downsampled (1 year), logs (30 days)
- **Availability**: Monitoring must be more available than what it monitors

---

## 2. Estimation

```
Services: 10,000
Metrics per service: 500 (counters, gauges, histograms)
Collection interval: 10 seconds
Metric writes: 10K × 500 / 10 = 500,000 data points/sec

Data point: (metric_name, tags, timestamp, value) ≈ 100 bytes
Metric storage/day: 500K × 86400 × 100B = 4.3 TB/day

Log lines: 10K services × 1000 lines/sec = 10M lines/sec
Avg log line: 500 bytes
Log storage/day: 10M × 86400 × 500B = 432 TB/day (compressed → ~40 TB)
```

---

## 3. High-Level Design

```
  ┌─────────────────────────────────────────────────┐
  │                 Services                         │
  │  ┌────┐ ┌────┐ ┌────┐    ┌────┐               │
  │  │Svc1│ │Svc2│ │Svc3│... │SvcN│               │
  │  └──┬─┘ └──┬─┘ └──┬─┘    └──┬─┘               │
  └─────┼──────┼──────┼─────────┼──────────────────┘
        │      │      │         │
        ▼      ▼      ▼         ▼
  ┌──────────────────────────────────────┐
  │          Collection Layer            │
  │  (Agents, Fluentd, StatsD, OTel)   │
  └─────────────┬────────────────────────┘
                │
  ┌─────────────▼────────────────────────┐
  │          Kafka (ingestion buffer)    │
  └───────┬──────────────────┬───────────┘
          │                  │
  ┌───────▼──────┐   ┌──────▼───────────┐
  │ Metrics      │   │ Log              │
  │ Pipeline     │   │ Pipeline         │
  └───────┬──────┘   └──────┬───────────┘
          │                  │
  ┌───────▼──────┐   ┌──────▼───────────┐
  │ Time-Series  │   │ Log Store        │
  │ DB           │   │ (Elasticsearch)  │
  └───────┬──────┘   └──────┬───────────┘
          │                  │
  ┌───────▼──────────────────▼───────────┐
  │          Query & Alert Layer         │
  │   (Grafana, Alertmanager)           │
  └──────────────────────────────────────┘
```

---

## 4. Deep Dive

### Metrics Collection

```
Push model (StatsD):
  Services send metrics to collector
  + Simple, fire-and-forget
  - Collector can be overwhelmed

Pull model (Prometheus):
  Collector scrapes /metrics endpoint on each service
  + Collector controls rate
  + Easy to detect if service is down (scrape fails)
  - Doesn't work well behind firewalls

Hybrid (OpenTelemetry):
  SDK in service → export to OTel Collector → route to backend
  Standard format, vendor-neutral
```

### Time-Series Database

```
Data model:
  metric_name{tag1=val1, tag2=val2} timestamp value
  
  http_requests_total{method="GET", status="200", service="api"} 
    1700000000 → 15234
    1700000010 → 15280
    1700000020 → 15310

Storage engine (similar to Gorilla / InfluxDB):
  - Column-oriented: timestamps in one column, values in another
  - Delta-of-delta encoding for timestamps:
    [0, 10, 10, 10, 10] → [0, 10, 0, 0, 0] → very compressible
  - XOR encoding for values (consecutive values are similar)
  - Compression ratio: 1.37 bytes/data point (Gorilla paper)

Write path:
  1. Buffer in memory (WAL for durability)
  2. When buffer full → flush to compressed block on disk
  3. Blocks organized by time window (e.g., 2 hours)

Read path:
  1. Parse query time range
  2. Identify relevant blocks
  3. Scan/decompress only needed blocks
  4. Apply aggregation (sum, avg, p99)
```

### Downsampling

```
Problem: Raw 10-second data for 1 year = too much storage

Solution: Downsample over time
  Last 24 hours: 10-second granularity (raw)
  Last 7 days: 1-minute granularity (avg, min, max, count)
  Last 30 days: 5-minute granularity
  Last 1 year: 1-hour granularity

Background job:
  Every hour: aggregate raw data → 1-min rollups
  Every day: aggregate 1-min → 5-min rollups
  Delete raw data older than retention period
```

### Log Pipeline

```
Collection:
  Fluentd/Filebeat agent on each host
  → Tail log files → parse → enrich (add hostname, service)
  → Forward to Kafka

Processing:
  Kafka → Log Processor (Flink/Logstash):
    - Parse structured logs (JSON) / unstructured (regex)
    - Extract fields: timestamp, level, message, trace_id
    - Filter noise (health checks, debug in prod)
    - Route: errors → alerts, all → storage

Storage (Elasticsearch):
  Index per day: logs-2024-01-15
  Sharded: 10-50 shards per index
  Hot-warm-cold architecture:
    Hot: today's logs (SSD, full replicas)
    Warm: last 7 days (HDD, fewer replicas)
    Cold: 8-30 days (compressed, minimal replicas)
    Delete: > 30 days
```

### Alerting

```
Alert rules:
  - Threshold: avg(cpu_usage{service="api"}) > 80% for 5 minutes
  - Rate: rate(error_count{service="api"}[5m]) > 100
  - Anomaly: value deviates > 3σ from historical baseline

Alert pipeline:
  1. Evaluate rules against time-series DB (every 30 seconds)
  2. If condition met → fire alert
  3. Deduplication: don't re-fire same alert within window
  4. Grouping: batch related alerts (same service)
  5. Routing: page on-call (PagerDuty), email team, Slack channel
  6. Escalation: if not ack'd in 15 min → escalate

Reducing noise:
  - Require condition sustained for N minutes (no flapping)
  - Inhibition: if parent alert fires, suppress child alerts
  - Silencing: mute during maintenance windows
```

### Distributed Tracing

```
Trace = end-to-end request journey across services

Trace ID: unique per request (propagated via headers)
Span: one operation within a trace
  { trace_id, span_id, parent_span_id, service, operation, 
    start_time, duration, status, tags }

User Request → API Gateway (span 1)
  → Auth Service (span 2)
  → Order Service (span 3)
    → Database (span 4)
    → Payment Service (span 5)

Storage: Cassandra or Elasticsearch (by trace_id)
Visualization: Jaeger / Zipkin waterfall diagram
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Metrics DB | Time-series (InfluxDB/Prometheus) | Optimized for time-series writes/queries |
| Log storage | Elasticsearch | Full-text search, aggregations |
| Ingestion buffer | Kafka | Absorb spikes, decouple pipelines |
| Collection | Pull (metrics) + Push (logs) | Appropriate for each data type |
| Retention | Downsampling + tiered storage | Cost management |
| Alerting | Rule-based + anomaly detection | Catch known and unknown issues |
