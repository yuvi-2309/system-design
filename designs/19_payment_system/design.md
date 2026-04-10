# Design: Payment System

## 1. Requirements

### Functional

- Process payments (credit card, debit, digital wallet)
- Refunds and chargebacks
- Payment status tracking
- Transaction history
- Multi-currency support
- Integration with payment providers (Stripe, PayPal)

### Non-Functional

- **Consistency**: Exactly-once payment processing — CRITICAL
- **Reliability**: 99.99% uptime
- **Security**: PCI DSS compliance, encryption at rest and in transit
- **Auditability**: Complete audit trail (immutable ledger)
- **Idempotency**: Retry-safe (network failures must not cause double charges)

---

## 2. Estimation

```
Transactions/day: 10M → 115 TPS
Peak: 3× = 350 TPS (Black Friday: 10×)
Avg transaction size: $50
Daily volume: $500M

Transaction record: ~500 bytes
Storage/year: 10M × 365 × 500B = 1.8 TB
```

---

## 3. High-Level Design

```
         ┌──────────┐
         │  Client   │
         └─────┬─────┘
               │
         ┌─────▼─────────────┐
         │  Payment Gateway  │
         └─────┬─────────────┘
               │
         ┌─────▼─────────────┐
         │  Payment Service  │ (idempotency, orchestration)
         └─────┬─────────────┘
               │
    ┌──────────┼──────────────┐
    ▼          ▼              ▼
┌────────┐ ┌──────────┐ ┌──────────┐
│ Ledger │ │ Payment  │ │ Wallet   │
│ Service│ │ Provider │ │ Service  │
│        │ │ (Stripe) │ │          │
└───┬────┘ └──────────┘ └──────────┘
    │
┌───▼────────────┐
│ Ledger DB      │
│ (append-only)  │
└────────────────┘
```

---

## 4. Deep Dive

### Payment Flow

```
1. Client submits payment:
   POST /api/v1/payments
   { order_id, amount, currency, payment_method, idempotency_key }

2. Payment Service:
   a. Check idempotency key → if seen before, return cached result
   b. Validate request (amount, currency, limits)
   c. Create payment record: status = PENDING
   d. Call Payment Provider (Stripe):
      → charge(amount, payment_method_token)
   e. On success:
      → Update status = COMPLETED
      → Write double-entry ledger records
      → Emit PaymentCompleted event
   f. On failure:
      → Update status = FAILED
      → Return error to client

3. Client receives: { payment_id, status, receipt }
```

### Idempotency (Exactly-Once)

```
Problem: Network timeout during payment → client retries → double charge?

Solution: Idempotency Key
  Client generates unique key per payment attempt (UUID)
  
  Server:
    1. Receive request with idempotency_key
    2. Check: SELECT * FROM idempotency_keys WHERE key = :key
    3. If found → return cached response (no re-processing)
    4. If not found:
       a. INSERT INTO idempotency_keys (key, status = 'PROCESSING')
       b. Process payment
       c. UPDATE idempotency_keys SET status = 'DONE', response = :resp
    5. Return response

  Table: idempotency_keys
    key:        VARCHAR (PK)
    status:     ENUM('PROCESSING', 'DONE')
    response:   JSONB
    created_at: TIMESTAMP
    TTL:        24 hours (auto-cleanup)
```

### Double-Entry Ledger

```
Every money movement = two ledger entries (debit + credit):

Buyer pays $100:
  Entry 1: Debit  buyer_account   $100  (money leaves buyer)
  Entry 2: Credit merchant_account $100  (money enters merchant)

Properties:
  - Append-only (never update or delete)
  - Sum of all debits = Sum of all credits (always balanced)
  - Complete audit trail
  
Table: ledger_entries
  entry_id:       BIGINT (PK)
  transaction_id: BIGINT
  account_id:     BIGINT
  amount:         DECIMAL
  type:           ENUM('DEBIT', 'CREDIT')
  currency:       CHAR(3)
  created_at:     TIMESTAMP
  description:    TEXT
```

### Handling Failures

```
Provider timeout:
  1. Record payment as PENDING
  2. Background reconciliation job checks provider status
  3. Provider returns SUCCESS → mark COMPLETED + ledger
  4. Provider returns FAILED → mark FAILED + notify

Provider returns unknown:
  Query provider API: GET /charges/{charge_id}
  Based on result → update status

Retry strategy:
  Exponential backoff: 1s, 2s, 4s, 8s (max 3 retries)
  Circuit breaker: if provider error rate > 50% → fail fast
```

### Refund Flow

```
POST /api/v1/payments/{id}/refund  { amount, reason }

1. Validate: original payment exists and is COMPLETED
2. Check refund eligibility (amount ≤ remaining, within window)
3. Call provider: refund(charge_id, amount)
4. On success:
   Ledger:
     Debit  merchant_account  $amount
     Credit buyer_account     $amount
   Create refund record
5. Emit RefundCompleted event
```

### Reconciliation

```
Daily job:
  1. Fetch all transactions from our ledger for the day
  2. Fetch settlement report from payment provider
  3. Compare line by line:
     → Match → OK
     → Mismatch → flag for investigation
  4. Generate reconciliation report
  
Catches: missed webhooks, partial failures, provider errors
```

---

## 5. Database

```sql
payments:
  payment_id:       BIGINT (PK)
  order_id:         BIGINT
  user_id:          BIGINT
  amount:           DECIMAL(19,4)
  currency:         CHAR(3)
  status:           ENUM('PENDING','COMPLETED','FAILED','REFUNDED')
  provider:         VARCHAR
  provider_ref:     VARCHAR
  idempotency_key:  VARCHAR (unique)
  created_at:       TIMESTAMP
  updated_at:       TIMESTAMP

ledger_entries:
  entry_id:         BIGINT (PK)
  transaction_id:   BIGINT
  account_id:       BIGINT
  amount:           DECIMAL(19,4)
  type:             ENUM('DEBIT','CREDIT')
  currency:         CHAR(3)
  created_at:       TIMESTAMP
```

---

## 6. Trade-Offs

| Decision | Choice | Why |
|----------|--------|-----|
| Idempotency | Client-generated key + server cache | Prevents double charges on retries |
| Ledger | Append-only double-entry | Auditability, balance verification |
| Provider failures | Async reconciliation | Catches all edge cases |
| Database | PostgreSQL | ACID for financial transactions |
| Payment tokens | Never store card numbers | PCI compliance |
| Consistency | Strong consistency (no eventual) | Money cannot be eventually consistent |
