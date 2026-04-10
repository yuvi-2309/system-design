# System Design Interview Preparation

A comprehensive, well-structured repository covering **system design fundamentals** and **26 classic design problems** — everything you need to ace the system design round.

---

## Repository Structure

```
system-design/
├── README.md                    ← You are here
├── ROADMAP.md                   ← 40-day study plan
├── interview_framework.md       ← Step-by-step interview approach
├── estimation_templates.md      ← Back-of-envelope formulas
│
├── fundamentals/                ← Core concepts (study these first)
│   ├── 01_networking/
│   │   ├── concepts.md          Theory & deep knowledge
│   │   ├── patterns.md          Common design patterns
│   │   └── cheatsheet.md        Quick interview reference
│   ├── 02_databases/
│   ├── 03_caching/
│   ├── 04_load_balancing/
│   ├── 05_message_queues/
│   ├── 06_storage/
│   ├── 07_scaling/
│   ├── 08_consistency_availability/
│   ├── 09_api_design/
│   └── 10_estimation/
│
└── designs/                     ← 26 full system design walkthroughs
    ├── 01_url_shortener/
    │   └── design.md
    ├── 02_rate_limiter/
    ├── 03_consistent_hashing/
    ├── ...
    └── 26_load_balancer/
```

---

## Fundamentals (10 Topics)

| # | Topic | What You'll Learn |
|---|-------|-------------------|
| 1 | Networking | DNS, HTTP/HTTPS, TCP/UDP, WebSockets, REST vs gRPC |
| 2 | Databases | SQL vs NoSQL, ACID, sharding, replication, indexing, CAP |
| 3 | Caching | Strategies, eviction policies, Redis, CDN caching |
| 4 | Load Balancing | L4 vs L7, algorithms, health checks, reverse proxy |
| 5 | Message Queues | Kafka, pub/sub, event-driven, delivery guarantees |
| 6 | Storage | Blob, object stores, HDFS, data lakes |
| 7 | Scaling | Horizontal vs vertical, stateless, microservices |
| 8 | Consistency & Availability | CAP, PACELC, quorum, consensus, leader election |
| 9 | API Design | REST, GraphQL, gRPC, rate limiting, pagination |
| 10 | Estimation | QPS, storage, bandwidth, latency numbers |

---

## Design Problems (26 Problems)

| # | Problem | Category |
|---|---------|----------|
| 1 | URL Shortener (TinyURL) | Storage & Hashing |
| 2 | Rate Limiter | API Infrastructure |
| 3 | Consistent Hashing | Distributed Systems |
| 4 | Key-Value Store | Databases |
| 5 | Unique ID Generator | Distributed Systems |
| 6 | News Feed / Twitter Timeline | Social & Feeds |
| 7 | Web Crawler | Data Ingestion |
| 8 | Notification System | Messaging |
| 9 | Chat System (WhatsApp) | Real-time Communication |
| 10 | Search Autocomplete | Search |
| 11 | YouTube / Video Streaming | Media & Streaming |
| 12 | Google Drive / Dropbox | File Storage & Sync |
| 13 | Google Maps | Geospatial |
| 14 | Nearby Friends / Proximity Service | Geospatial |
| 15 | Uber / Ride Sharing | Real-time Location |
| 16 | Ticketmaster / Booking System | Inventory & Concurrency |
| 17 | Instagram / Photo Sharing | Social & Media |
| 18 | Pastebin | Storage |
| 19 | Payment System (Stripe) | Fintech & Reliability |
| 20 | E-commerce (Amazon) | Full-stack Design |
| 21 | Distributed Cache (Redis) | Caching |
| 22 | Distributed Message Queue (Kafka) | Messaging Infrastructure |
| 23 | Search Engine (Google) | Search & Indexing |
| 24 | Metrics & Logging System | Observability |
| 25 | Stock Exchange / Trading Platform | Low Latency |
| 26 | Load Balancer | Networking Infrastructure |

### Each design includes:
- Functional & non-functional requirements
- Back-of-envelope estimation (QPS, storage, bandwidth)
- API design
- High-level architecture (text-based diagrams)
- Database schema & choice
- Deep dives (scaling bottlenecks, failure handling)
- Trade-offs discussed

---

## How to Use This Repo

### Study Order
1. **Read `interview_framework.md`** — Learn the interview structure first
2. **Study `estimation_templates.md`** — Master back-of-envelope math
3. **Work through `fundamentals/`** — Build core knowledge (topics 01-10)
4. **Solve `designs/`** — Practice full design problems
5. **Follow `ROADMAP.md`** — Use the 40-day plan for structured prep

### Daily Workflow
1. Open the day's topic from the roadmap
2. Read `concepts.md` for deep understanding
3. Review `patterns.md` for design patterns
4. Use `cheatsheet.md` for quick revision before interviews

---

## Progress Tracker

### Fundamentals
| # | Topic | Status |
|---|-------|--------|
| 1 | Networking | ⬜ |
| 2 | Databases | ⬜ |
| 3 | Caching | ⬜ |
| 4 | Load Balancing | ⬜ |
| 5 | Message Queues | ⬜ |
| 6 | Storage | ⬜ |
| 7 | Scaling | ⬜ |
| 8 | Consistency & Availability | ⬜ |
| 9 | API Design | ⬜ |
| 10 | Estimation | ⬜ |

### Designs
| # | Problem | Status |
|---|---------|--------|
| 1 | URL Shortener | ⬜ |
| 2 | Rate Limiter | ⬜ |
| 3 | Consistent Hashing | ⬜ |
| 4 | Key-Value Store | ⬜ |
| 5 | Unique ID Generator | ⬜ |
| 6 | News Feed | ⬜ |
| 7 | Web Crawler | ⬜ |
| 8 | Notification System | ⬜ |
| 9 | Chat System | ⬜ |
| 10 | Search Autocomplete | ⬜ |
| 11 | YouTube | ⬜ |
| 12 | Google Drive | ⬜ |
| 13 | Google Maps | ⬜ |
| 14 | Nearby Friends | ⬜ |
| 15 | Uber | ⬜ |
| 16 | Ticketmaster | ⬜ |
| 17 | Instagram | ⬜ |
| 18 | Pastebin | ⬜ |
| 19 | Payment System | ⬜ |
| 20 | E-commerce | ⬜ |
| 21 | Distributed Cache | ⬜ |
| 22 | Distributed Message Queue | ⬜ |
| 23 | Search Engine | ⬜ |
| 24 | Metrics & Logging | ⬜ |
| 25 | Stock Exchange | ⬜ |
| 26 | Load Balancer | ⬜ |

**Status Key:** ⬜ Not Started → 🟡 In Progress → ✅ Completed