# Design: Uber / Ride Sharing

## 1. Requirements

### Functional

- Rider requests a ride (pickup, dropoff)
- Match rider with nearest available driver
- Real-time driver location tracking
- ETA calculation
- Fare calculation
- Trip history

### Non-Functional

- **Low latency**: Match in < 5 seconds
- **Scale**: 100M riders, 5M drivers, 20M trips/day
- **Real-time**: Driver location updates every 3-5 seconds
- **High availability**: 99.99%

---

## 2. Estimation

```
Active drivers (any time): 500K
Location updates: 500K × (1/4s) = 125,000 updates/sec
Trip requests: 20M / 100K = 200 QPS
Peak requests: 600 QPS (rush hour)

Location data per driver: 32 bytes
Active driver locations: 500K × 32B = 16 MB → easily in memory
```

---

## 3. High-Level Design

```
     ┌─────────────┐            ┌─────────────┐
     │  Rider App  │            │  Driver App │
     └──────┬──────┘            └──────┬──────┘
            │                          │
     ┌──────▼──────────────────────────▼──────┐
     │              API Gateway               │
     └──────┬──────────────────────────┬──────┘
            │                          │
   ┌────────▼──────┐          ┌───────▼───────┐
   │  Trip Service │          │  Location     │
   │               │          │  Service      │
   └───┬───────────┘          └───┬───────────┘
       │                          │
   ┌───▼──────┐              ┌───▼──────────┐
   │ Matching │              │ Location     │
   │ Service  │              │ Index        │
   └───┬──────┘              │ (Geospatial) │
       │                     └──────────────┘
   ┌───▼──────────┐
   │ Fare/ETA     │
   │ Service      │
   └──────────────┘
```

---

## 4. Deep Dive

### Ride Request Flow

```
1. Rider opens app → sees ETA and estimated fare
2. Rider requests ride (pickup, dropoff)
3. Trip Service → Matching Service:
   a. Query Location Index: "Drivers within 3 km of pickup"
   b. Filter: available drivers only
   c. Rank: by distance, rating, driver type
   d. Send request to best driver
4. Driver accepts/declines (30s timeout, then next driver)
5. Driver matched → both see each other on map
6. Driver en route → rider sees real-time location
7. Pickup → trip starts → fare meter running
8. Dropoff → fare calculated → payment processed
```

### Driver Location Tracking

```
Driver app → every 3-5 seconds → Location Service

Location Service:
  1. Update driver's position in Location Index
  2. If on active trip → send update to rider (via WebSocket)
  3. Store in Location History (for analytics)
```

### Geospatial Index for Matching

#### Approach: Geohash + Redis

```
Driver location → Geohash (precision 6 = ~1.2 km × 0.6 km)

Redis:
  geohash:{cell} → Set of driver_ids
  driver:{id} → { lat, lng, status, vehicle_type }

Find nearby drivers:
  1. Geohash rider's pickup location
  2. Get 9 surrounding cells (geohash neighbors)
  3. SUNION all driver sets from those cells
  4. Filter by status = 'available'
  5. Calculate exact distances, rank
```

#### Approach: Quadtree

```
Recursively divide map into quadrants:
  Root
  ├── NW → if > 100 drivers, subdivide further
  ├── NE → ...
  ├── SW → ...
  └── SE → ...

Query: Find all drivers in cells overlapping with radius circle
Update: Move driver from old cell to new cell
```

### Matching Algorithm

```
Simple:
  nearest_available_driver(pickup_location)

Better:
  1. Find all available drivers within 3 km
  2. Score each:
     score = w1 × (1/distance) + w2 × rating + w3 × (1/ETA_to_pickup)
  3. Send to highest-scored driver
  4. If declined → next driver (cascade)
  
Even better (batch matching):
  Collect ride requests for 2-3 seconds
  Solve assignment problem: maximize total matches
  (Hungarian algorithm / linear programming)
```

### ETA Calculation

```
ETA to rider = routing_time(driver_location → pickup)
Trip ETA = routing_time(pickup → dropoff)

Using: Road graph + real-time traffic + Contraction Hierarchies
Update ETA every 30 seconds during trip
```

### Fare Calculation

```
Base fare + (distance × per_km_rate) + (time × per_min_rate) + surge_multiplier

Surge pricing:
  demand_in_area / supply_in_area > threshold → surge
  surge_multiplier = f(demand/supply ratio)
  
  Display surge to rider before booking
  Update every 5 minutes per area
```

### Trip State Machine

```
REQUESTED → DRIVER_ASSIGNED → DRIVER_EN_ROUTE → ARRIVED → 
TRIP_STARTED → TRIP_COMPLETED → PAYMENT_PROCESSED

Each state transition:
  - Notify rider and driver
  - Update trip record
  - Log for analytics
```

---

## 5. Database

```
trips:
  trip_id:       BIGINT (PK)
  rider_id:      BIGINT
  driver_id:     BIGINT
  pickup:        POINT (lat, lng)
  dropoff:       POINT (lat, lng)
  status:        ENUM
  fare:          DECIMAL
  distance:      FLOAT
  duration:      INT (seconds)
  requested_at:  TIMESTAMP
  completed_at:  TIMESTAMP

drivers:
  driver_id:     BIGINT (PK)
  name:          VARCHAR
  vehicle_type:  ENUM
  rating:        FLOAT
  status:        ENUM('available', 'on_trip', 'offline')
  current_lat:   DOUBLE
  current_lng:   DOUBLE

location_history: (time-series, Cassandra)
  driver_id, timestamp, lat, lng
```

---

## 6. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Location index | Geohash + Redis | Fast proximity queries, easy updates |
| Matching | Nearest + scoring | Balance speed and quality |
| Real-time | WebSocket | Continuous location updates |
| Trip DB | PostgreSQL | ACID for financial/trip data |
| Location history | Cassandra | Write-heavy time-series |
| ETA | Contraction Hierarchies + traffic | Fast, accurate |
