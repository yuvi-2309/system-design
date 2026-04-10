# Design: E-commerce Platform (Amazon)

## 1. Requirements

### Functional

- Product catalog (search, browse, categories)
- Shopping cart
- Checkout and payment
- Order management (tracking, history)
- Inventory management
- Reviews and ratings

### Non-Functional

- **High availability**: 99.99%
- **Consistency**: Inventory must not oversell
- **Scale**: 500M products, 300M users, 5M orders/day
- **Low latency**: Search < 200ms, checkout < 1s
- **Peak handling**: 10× normal during sales events

---

## 2. Estimation

```
DAU: 100M
Product catalog: 500M products, avg 5 KB = 2.5 TB
Product images: 500M × 5 images × 500 KB = 1.25 PB
Orders/day: 5M → 58 TPS, peak 580 TPS
Search QPS: 100M × 10 searches/day = 1B → 11,500 QPS
Cart operations: 100M × 20/day = 2B → 23,000 QPS
```

---

## 3. High-Level Design

```
          ┌──────────┐
          │  Client   │
          └─────┬─────┘
                │
          ┌─────▼──────┐
          │ API Gateway │
          └─────┬──────┘
                │
 ┌──────┬───────┼────────┬──────────┐
 ▼      ▼       ▼        ▼          ▼
Catalog Cart  Order   Inventory  Payment
Service Svc   Service  Service    Service
 │      │       │        │          │
 ▼      ▼       ▼        ▼          ▼
Elastic Redis  Order   Inventory  Payment
Search         DB      DB         Provider
```

---

## 4. Deep Dive

### Product Catalog

```
Storage:
  PostgreSQL: product metadata (structured queries, joins)
  Elasticsearch: full-text search, faceted filtering
  S3 + CDN: product images

Sync: DB → Kafka → Elasticsearch (CDC with Debezium)

Search:
  "wireless bluetooth headphones under $50"
  → Elasticsearch query:
    bool: must(match "wireless bluetooth headphones")
    filter: range(price ≤ 50), term(category: "electronics")
    sort: relevance + popularity + recency
    facets: brand, rating, price range
```

### Shopping Cart

```
Storage: Redis (session-based, fast)
  Key: cart:{user_id}
  Value: Hash { product_id → { quantity, price_snapshot, added_at } }
  TTL: 30 days

Cart merge (logged-out → login):
  Merge guest cart + user cart, keep higher quantities

Price at checkout:
  Never trust client price → re-fetch current price
  Price snapshot in cart is for display only
```

### Checkout Flow

```
1. Client: POST /api/v1/checkout
2. Validate cart items (price, availability)
3. Reserve inventory (temporary hold)
4. Calculate totals (items + tax + shipping)
5. Process payment (idempotent, with retry)
6. On payment success:
   a. Confirm inventory deduction
   b. Create order record
   c. Clear cart
   d. Send confirmation (email/push)
   e. Emit OrderCreated event → fulfillment pipeline
7. On payment failure:
   a. Release inventory hold
   b. Return error to client
```

### Inventory Management

```
Problem: Two users buy last item simultaneously → oversell

Solution: Optimistic locking with quantity check

UPDATE inventory 
SET quantity = quantity - :order_qty
WHERE product_id = :pid 
  AND quantity >= :order_qty;

→ rows_affected = 1: success
→ rows_affected = 0: out of stock

For high-demand items (flash sales):
  Redis atomic decrement:
    DECRBY inventory:{product_id} {quantity}
    If result < 0 → INCRBY to restore → reject
  
  Sync Redis → DB periodically + on checkout
```

### Order State Machine

```
CREATED → PAYMENT_PENDING → PAID → PROCESSING → SHIPPED → DELIVERED

                                                        → RETURN_REQUESTED → RETURNED
                         → PAYMENT_FAILED → CANCELLED
                                          → REFUNDED

Each transition triggers events:
  PAID → notify warehouse
  SHIPPED → update tracking, notify user
  DELIVERED → enable review, start return window
```

### Database Schema

```sql
products:
  product_id:    BIGINT (PK)
  name:          VARCHAR
  description:   TEXT
  price:         DECIMAL(10,2)
  category_id:   BIGINT
  seller_id:     BIGINT
  images:        JSONB (S3 URLs)
  attributes:    JSONB
  created_at:    TIMESTAMP

inventory:
  product_id:    BIGINT (PK)
  warehouse_id:  BIGINT
  quantity:      INT
  reserved:      INT
  version:       INT

orders:
  order_id:      BIGINT (PK)
  user_id:       BIGINT
  status:        VARCHAR
  total:         DECIMAL(10,2)
  shipping_addr: JSONB
  created_at:    TIMESTAMP

order_items:
  order_id:      BIGINT
  product_id:    BIGINT
  quantity:       INT
  unit_price:    DECIMAL(10,2)
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Search | Elasticsearch | Full-text, facets, fast |
| Cart | Redis | Sub-ms reads, session-friendly |
| Inventory | Optimistic lock + Redis for hot items | Prevent oversell without bottleneck |
| Orders | PostgreSQL | ACID for financial data |
| Catalog sync | CDC via Kafka | Real-time search index updates |
| Images | S3 + CDN | Scalable, fast global delivery |
