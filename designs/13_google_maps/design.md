# Design: Google Maps

## 1. Requirements

### Functional

- Display map tiles at different zoom levels
- Find routes (driving, walking, transit)
- Real-time traffic updates
- Search for places (POI — Points of Interest)
- ETA (Estimated Time of Arrival)

### Non-Functional

- **Low latency**: Map tiles load in < 200ms, routing in < 1s
- **High availability**: 99.99%
- **Scale**: 1B MAU, billions of map tile requests/day
- **Accuracy**: Routing should be optimal

---

## 2. Estimation

```
DAU: 300M
Map tile requests/user/day: 100 (zoom, pan, navigate)
Tile QPS: 300M × 100 / 100K = 300,000 QPS
Route requests: 300M × 2 / 100K = 6,000 QPS
Peak tile QPS: 900,000

Map tile size: 256×256 PNG ≈ 30 KB
Tile storage: 21 zoom levels, ~4.6 trillion tiles at max zoom
  Pre-render popular zoom levels (0-15): ~1 PB
  Render on demand for deep zoom

Bandwidth: 300K QPS × 30 KB = 9 GB/s → CDN
```

---

## 3. High-Level Design

```
          ┌──────────┐
          │  Client   │
          └─────┬─────┘
                │
          ┌─────▼──────┐
          │    CDN     │ ← (most tile requests)
          └─────┬──────┘
                │
    ┌───────────┼─────────────┐
    ▼           ▼             ▼
┌────────┐ ┌──────────┐ ┌──────────┐
│ Tile   │ │ Routing  │ │ Search   │
│ Service│ │ Service  │ │ Service  │
└───┬────┘ └─────┬────┘ └─────┬────┘
    │            │            │
┌───▼────┐ ┌────▼─────┐ ┌────▼──────┐
│ Tile   │ │ Graph    │ │ Places   │
│ Store  │ │ Database │ │ Index    │
│ (S3)   │ │          │ │(Elastic) │
└────────┘ └──────────┘ └──────────┘
                │
          ┌─────▼──────┐
          │  Traffic   │
          │  Service   │
          └────────────┘
```

---

## 4. Deep Dive

### Map Tiling System

```
Zoom level 0: 1 tile (entire world)
Zoom level 1: 4 tiles (2×2)
Zoom level 2: 16 tiles (4×4)
...
Zoom level 21: ~4.4 trillion tiles

Each zoom level: 2^zoom × 2^zoom tiles
Tile coordinates: (zoom, x, y) → tile_image
URL: /tiles/{zoom}/{x}/{y}.png
```

**Pre-rendering**: Pre-render zoom levels 0-14 (most used). Render 15+ on demand or pre-render for urban areas.

### Routing Algorithm

#### Dijkstra's (Basic)

- Shortest path from source to destination
- Too slow for large graphs (explores too many nodes)

#### A* (Better)

- Dijkstra's + heuristic (straight-line distance to destination)
- Faster because it explores fewer nodes
- Still slow for continent-scale routing

#### Contraction Hierarchies (Production)

```
Preprocessing:
  1. Rank nodes by importance (highways > local roads)
  2. Contract less important nodes, add shortcut edges
  3. Create hierarchical graph

Query:
  1. Bidirectional search from source and destination
  2. Meet in the middle on higher-level roads
  3. Ultra-fast: milliseconds for cross-country routes

Preprocessing: hours/days
Query time: < 1ms (compared to seconds for Dijkstra)
```

### Road Network as Graph

```
Nodes: Intersections, road endpoints
Edges: Road segments

Edge weights:
  - Distance (meters)
  - Time (based on speed limit + traffic)
  - Tolls (for avoid-tolls routing)
  
Road segments:
  segment_id, start_node, end_node, distance, speed_limit, road_type, geometry
```

### Real-Time Traffic

```
Data sources:
  - GPS data from mobile users (aggregated, anonymized)
  - Traffic sensors on roads
  - Incident reports
  - Event data (concerts, sports)

Processing:
  GPS traces → Kafka → Stream processor (Flink)
    → Map-match to road segments
    → Calculate current speed per segment
    → Compare with free-flow speed → congestion level
    → Update edge weights in routing graph

Traffic levels:
  Green: Speed ≥ 80% of free-flow
  Yellow: Speed 40-80%
  Red: Speed < 40%
```

### ETA Calculation

```
Route: [segment_1, segment_2, ..., segment_n]

ETA = Σ (segment_length / current_speed(segment))
    + Σ turn_penalties
    + traffic_light_delays

Adjustments:
  - Time of day (rush hour prediction)
  - Day of week
  - Weather conditions
  - Historical patterns
```

### Place Search (Geospatial Index)

```
How to find "coffee shops near me"?

Geospatial Indexing:
  - Geohash: Encode lat/lng into string prefix
    (37.7749, -122.4194) → "9q8yyk"
    Nearby locations share prefix
  
  - Quadtree: Recursively divide 2D space into quadrants
  
  - R-tree: Balanced tree for spatial data (used by PostGIS)

Query:
  "Coffee shops within 1 km of (37.7749, -122.4194)"
  → Geohash range query or R-tree search
  → Filter by category
  → Rank by rating, distance
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Tiles | Pre-rendered + CDN | Ultra-low latency for display |
| Routing | Contraction Hierarchies | Sub-millisecond queries |
| Traffic | Real-time GPS aggregation | Accurate current conditions |
| Geo-index | Geohash / Quadtree | Efficient proximity queries |
| Map storage | S3 + CDN | Global delivery, cost-effective |
