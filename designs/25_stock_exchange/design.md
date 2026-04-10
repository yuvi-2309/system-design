# Design: Stock Exchange / Trading Platform

## 1. Requirements

### Functional

- Place orders (buy/sell, market/limit)
- Order matching engine (match buy and sell orders)
- Real-time price updates and order book
- Trade execution and settlement
- Portfolio management
- Market data feed

### Non-Functional

- **Ultra-low latency**: Order matching in < 1ms (microseconds ideally)
- **High throughput**: 100K+ orders/sec
- **Consistency**: No partial fills without consent, no phantom trades
- **Fairness**: Strict time-priority ordering (FIFO)
- **Availability**: 99.999% during trading hours
- **Auditability**: Every order and trade recorded

---

## 2. Estimation

```
Active traders: 10M
Orders/day: 1B → peak 50K orders/sec
Trades/day: 500M
Symbols: 10,000 (stocks, ETFs)
Order book depth: avg 10K orders per symbol

Market data updates: 10K symbols × 100 updates/sec = 1M updates/sec
Market data subscribers: 1M concurrent connections
```

---

## 3. High-Level Design

```
   Traders                                    Market Data
  ┌──────┐ ┌──────┐                          Subscribers
  │ T1   │ │ T2   │                          ┌──────┐
  └──┬───┘ └──┬───┘                          │ Sub  │
     │        │                               └──▲───┘
     └───┬────┘                                  │
         │                                       │
  ┌──────▼──────┐                         ┌──────┴──────┐
  │  Gateway    │                         │ Market Data │
  │  (validate, │                         │ Publisher   │
  │   rate limit)│                         └──────▲──────┘
  └──────┬──────┘                                │
         │                                       │
  ┌──────▼──────┐    ┌─────────────┐     ┌──────┴──────┐
  │  Sequencer  │───▶│  Matching   │────▶│  Trade      │
  │  (ordering) │    │  Engine     │     │  Processor  │
  └─────────────┘    └─────────────┘     └─────────────┘
```

---

## 4. Deep Dive

### Order Types

```
Market Order: Buy/sell at best available price (immediate)
Limit Order: Buy/sell at specific price or better
  Buy limit: execute at limit price or lower
  Sell limit: execute at limit price or higher
Stop Order: Becomes market order when price hits trigger
Cancel Order: Remove pending order from book
```

### Order Book

```
Per symbol, two sorted lists:

Buy side (bids):         Sell side (asks):
Price  | Qty | Time      Price  | Qty | Time
$150.00  500   10:01:01  $150.05  300   10:01:02
$149.95  200   10:01:03  $150.10  100   10:01:01
$149.90 1000   10:00:58  $150.15  750   10:01:00

Best bid: $150.00        Best ask: $150.05
Spread: $0.05

Data structure:
  Sorted map: price → queue of orders (FIFO)
  std::map<Price, std::deque<Order>>
  
  Operations:
    Add order: O(log P) where P = number of price levels
    Cancel order: O(1) with order_id → order lookup
    Match: O(1) check best bid vs best ask
```

### Matching Engine

```
Core matching loop (single-threaded per symbol):

  while best_bid >= best_ask:
    buy_order = top of bid queue at best_bid
    sell_order = top of ask queue at best_ask
    
    match_qty = min(buy_order.remaining, sell_order.remaining)
    match_price = sell_order.price  (price-time priority)
    
    Execute trade(buy_order, sell_order, match_qty, match_price)
    
    Update quantities
    If order fully filled → remove from book
    
    Update best_bid / best_ask

Why single-threaded per symbol?
  - No locks needed → faster
  - Deterministic ordering (FIFO guaranteed)
  - One symbol's engine: handles ~100K matches/sec easily
  - Parallelize across symbols (different threads/cores)
```

### Sequencer (Total Ordering)

```
Problem: Multiple gateways receive orders → must establish global sequence

Solution: Sequencer assigns monotonic sequence numbers
  All orders for a symbol → single sequencer → matching engine

  Order arrives → Sequencer stamps: { seq: 1000001, timestamp, order }
  Matching engine processes in strict sequence order

  This guarantees fairness: earlier orders always processed first
```

### Low-Latency Architecture

```
Techniques:
  1. Kernel bypass: DPDK / RDMA for network I/O
     Skip OS network stack → direct NIC ↔ application
  
  2. Lock-free data structures:
     Ring buffers (LMAX Disruptor pattern)
     CAS operations instead of mutexes
  
  3. Memory pre-allocation:
     No garbage collection during trading
     Object pools for orders, trades
  
  4. CPU pinning:
     Pin matching engine thread to dedicated CPU core
     No context switching
  
  5. Hot path optimization:
     Critical path: receive → sequence → match → publish
     No disk I/O on hot path (log asynchronously)
     No memory allocation on hot path
```

### Market Data Distribution

```
After each trade or order book change:
  1. Matching engine emits event
  2. Market data publisher constructs update:
     { symbol, best_bid, best_ask, last_price, volume, timestamp }
  3. Multicast to subscribers (UDP multicast for co-located)
  4. WebSocket for retail (with throttling: max 10 updates/sec)

Levels of data:
  L1: Best bid/ask, last trade price
  L2: Top 5-10 price levels with aggregated quantity
  L3: Full order book (every individual order)
```

### Risk Management

```
Pre-trade risk checks (on hot path, must be fast):
  - Position limits: trader can't exceed max position
  - Order size limits: no single order > X shares
  - Price collar: reject orders too far from market price
  - Fat finger check: order value > $10M → require confirmation
  - Circuit breaker: halt trading if price moves > 10% in 5 min

Post-trade:
  - Mark-to-market portfolio valuation
  - Margin checks
  - Regulatory reporting
```

### Trade Settlement

```
Trade execution → Settlement (typically T+1 or T+2):

1. Trade matched → trade record created
2. Clearing house validates (both sides have assets/cash)
3. Netting: aggregate all trades per counterparty pair
4. Settlement: transfer cash and securities
5. Update positions in portfolio system

All trades logged in immutable audit trail (append-only ledger)
```

---

## 5. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Matching | Single-threaded per symbol | Deterministic, no locks, FIFO guaranteed |
| Latency | Kernel bypass + lock-free | Microsecond processing |
| Ordering | Central sequencer | Fair, total order |
| Order book | Sorted map + FIFO queues | O(log P) insert, O(1) match |
| Market data | UDP multicast + WebSocket | Low latency for co-located, accessible for retail |
| Persistence | Async logging (not on hot path) | Don't slow down matching |
