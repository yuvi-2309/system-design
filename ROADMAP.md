# System Design Study Roadmap

A structured 8-week plan covering fundamentals and all 26 design problems.

---

## Week 1: Foundation

| Day | Topic | Materials |
|-----|-------|-----------|
| 1 | Networking | `fundamentals/01_networking/` (all 3 files) |
| 2 | Databases | `fundamentals/02_databases/` (all 3 files) |
| 3 | Caching | `fundamentals/03_caching/` (all 3 files) |
| 4 | Load Balancing | `fundamentals/04_load_balancing/` (all 3 files) |
| 5 | Message Queues | `fundamentals/05_message_queues/` (all 3 files) |
| 6 | Storage + Scaling | `fundamentals/06_storage/` + `fundamentals/07_scaling/` |
| 7 | Review — redo all 7 cheatsheets from memory |

## Week 2: Foundation (cont.) + First Designs

| Day | Topic | Materials |
|-----|-------|-----------|
| 1 | Consistency & Availability | `fundamentals/08_consistency_availability/` |
| 2 | API Design | `fundamentals/09_api_design/` |
| 3 | Estimation | `fundamentals/10_estimation/` + `estimation_templates.md` |
| 4 | Interview Framework | `interview_framework.md` — practice the 6-phase approach |
| 5 | URL Shortener | `designs/01_url_shortener/` — easiest warm-up |
| 6 | Rate Limiter | `designs/02_rate_limiter/` |
| 7 | Review — practice estimation for URL Shortener and Rate Limiter |

## Week 3: Core Building Blocks

| Day | Topic | Materials |
|-----|-------|-----------|
| 1 | Consistent Hashing | `designs/03_consistent_hashing/` |
| 2 | Key-Value Store | `designs/04_key_value_store/` |
| 3 | Unique ID Generator | `designs/05_unique_id_generator/` |
| 4 | Pastebin | `designs/18_pastebin/` (simple, reinforces basics) |
| 5 | Distributed Cache | `designs/21_distributed_cache/` |
| 6 | Distributed Message Queue | `designs/22_distributed_message_queue/` |
| 7 | Review — draw HLD diagrams for all 6 from memory |

## Week 4: Social & Communication

| Day | Topic | Materials |
|-----|-------|-----------|
| 1 | News Feed / Twitter | `designs/06_news_feed/` |
| 2 | Instagram | `designs/17_instagram/` |
| 3 | Chat System | `designs/09_chat_system/` |
| 4 | Notification System | `designs/08_notification_system/` |
| 5 | Search Autocomplete | `designs/10_search_autocomplete/` |
| 6 | Mock interview practice — pick 1 design, present in 45 min |
| 7 | Review — compare fan-out strategies across News Feed & Instagram |

## Week 5: Media & Storage

| Day | Topic | Materials |
|-----|-------|-----------|
| 1 | YouTube / Video Streaming | `designs/11_youtube/` |
| 2 | Google Drive / Dropbox | `designs/12_google_drive/` |
| 3 | Web Crawler | `designs/07_web_crawler/` |
| 4 | Search Engine | `designs/23_search_engine/` |
| 5 | Metrics & Logging | `designs/24_metrics_logging/` |
| 6 | Mock interview practice — pick 1 design |
| 7 | Review — compare storage engines: LSM-Tree vs B-Tree vs Log |

## Week 6: Location & Real-Time

| Day | Topic | Materials |
|-----|-------|-----------|
| 1 | Google Maps | `designs/13_google_maps/` |
| 2 | Nearby Friends | `designs/14_nearby_friends/` |
| 3 | Uber / Ride Sharing | `designs/15_uber/` |
| 4 | Ticketmaster | `designs/16_ticketmaster/` |
| 5 | Load Balancer | `designs/26_load_balancer/` |
| 6 | Mock interview — geospatial design |
| 7 | Review — compare geospatial approaches: Geohash vs Quadtree vs R-tree |

## Week 7: Business Systems

| Day | Topic | Materials |
|-----|-------|-----------|
| 1 | Payment System | `designs/19_payment_system/` |
| 2 | E-commerce | `designs/20_ecommerce/` |
| 3 | Stock Exchange | `designs/25_stock_exchange/` |
| 4 | Mock interview — full 45-minute simulation |
| 5 | Mock interview — full 45-minute simulation |
| 6 | Revisit weakest 2 designs from weeks 3-6 |
| 7 | Review — compare consistency requirements across Payment, Stock, Ticketmaster |

## Week 8: Final Review & Mock Interviews

| Day | Topic |
|-----|-------|
| 1 | Review all 10 cheatsheets — can you reproduce key facts? |
| 2 | Speed round: HLD diagram for 5 random designs (10 min each) |
| 3 | Estimation speed round: do 5 estimations (5 min each) |
| 4 | Full mock interview #1 (random design) |
| 5 | Full mock interview #2 (random design) |
| 6 | Full mock interview #3 (random design) |
| 7 | Light review, rest, confidence building |

---

## Daily Workflow

```
1. Read concept material (20 min)
2. Study the design (30 min)
3. Close materials and reproduce the design from memory:
   - Requirements (2 min)
   - Estimation (5 min)
   - API (3 min)
   - HLD diagram (5 min)
   - Deep dive on 2 components (10 min)
4. Compare with original — note gaps (10 min)
5. Add to personal notes / flashcards
```

## Progress Tracker

Use this to track your progress. Mark ✅ when you've completed and can reproduce a design from memory.

```
Fundamentals:
[ ] 01 Networking      [ ] 06 Storage
[ ] 02 Databases       [ ] 07 Scaling
[ ] 03 Caching         [ ] 08 Consistency
[ ] 04 Load Balancing  [ ] 09 API Design
[ ] 05 Message Queues  [ ] 10 Estimation

Designs:
[ ] 01 URL Shortener       [ ] 14 Nearby Friends
[ ] 02 Rate Limiter        [ ] 15 Uber
[ ] 03 Consistent Hashing  [ ] 16 Ticketmaster
[ ] 04 Key-Value Store     [ ] 17 Instagram
[ ] 05 Unique ID Generator [ ] 18 Pastebin
[ ] 06 News Feed           [ ] 19 Payment System
[ ] 07 Web Crawler         [ ] 20 E-commerce
[ ] 08 Notification System [ ] 21 Distributed Cache
[ ] 09 Chat System         [ ] 22 Distributed MQ
[ ] 10 Search Autocomplete [ ] 23 Search Engine
[ ] 11 YouTube             [ ] 24 Metrics & Logging
[ ] 12 Google Drive        [ ] 25 Stock Exchange
[ ] 13 Google Maps         [ ] 26 Load Balancer
```
