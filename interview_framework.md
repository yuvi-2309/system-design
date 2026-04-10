# System Design Interview Framework

A step-by-step guide for your 45-60 minute system design interview.

---

## Time Allocation

| Phase | Time | What You Do |
|-------|------|-------------|
| **1. Requirements** | 5 min | Clarify scope, features, constraints |
| **2. Estimation** | 3-5 min | Back-of-envelope math |
| **3. API Design** | 3-5 min | Define core APIs |
| **4. High-Level Design** | 10-15 min | Draw architecture diagram |
| **5. Deep Dive** | 15-20 min | Address specific challenges |
| **6. Wrap-Up** | 5 min | Trade-offs, bottlenecks, improvements |

---

## Phase 1: Requirements (5 min)

### Functional Requirements

Ask: "What are the core features?"

**Questions to ask:**

- "Who are the users? How many?"
- "What are the top 3-5 features we're designing?"
- "What does the user flow look like?"
- "Any specific features to focus on or skip?"

**Example (Design Twitter):**

- Post tweets (text, images)
- News feed (timeline)
- Follow users
- Search tweets

### Non-Functional Requirements

Ask: "What are the quality attributes?"

**Key NFRs to discuss:**

| NFR | Question |
|-----|----------|
| Scale | "How many users? DAU?" |
| Availability | "What uptime target? 99.9%? 99.99%?" |
| Latency | "What's acceptable latency? (<200ms?)" |
| Consistency | "Does this need strong or eventual consistency?" |
| Durability | "Can we afford any data loss?" |

### Scope Boundaries

- "Should we design the full system or focus on X?"
- "Are we designing for a single region or global?"
- Explicitly **state what you're NOT designing** to manage scope

---

## Phase 2: Estimation (3-5 min)

### Do This Quickly

```
1. DAU: ___
2. Read QPS: DAU × reads_per_user / 100K = ___
3. Write QPS: DAU × writes_per_user / 100K = ___
4. Peak QPS: QPS × 3 = ___
5. Storage (daily): writes_per_day × avg_size = ___
6. Storage (5 years): daily × 1825 = ___
7. Bandwidth: QPS × avg_response_size = ___
8. Cache: hot_data (20%) × avg_size = ___
```

### Pro Tip

- Round aggressively (86,400 ≈ 100,000)
- State your assumptions clearly
- Don't spend more than 5 minutes here

---

## Phase 3: API Design (3-5 min)

### Template

```
POST /api/v1/resource
  Request: { field1, field2 }
  Response: { id, field1, field2, created_at }

GET /api/v1/resource/{id}
  Response: { id, field1, field2, created_at }

GET /api/v1/resource?filter=value&cursor=abc&limit=20
  Response: { items: [...], next_cursor: "..." }
```

### Key Points

- Use REST conventions
- Include pagination for list endpoints
- Mention authentication (JWT/API key)
- Keep it brief — 3-4 core endpoints

---

## Phase 4: High-Level Design (10-15 min)

### Drawing the Architecture

Start from the client and work inward:

```
Client → CDN → Load Balancer → API Servers → Cache → Database
                                    ↕
                              Message Queue → Workers
                                    ↕
                              Object Storage (S3)
```

### Must-Include Components

| Component | When to Include |
|-----------|----------------|
| **Load Balancer** | Always |
| **API Servers** | Always |
| **Database** | Always (state what type — SQL/NoSQL) |
| **Cache (Redis)** | Read-heavy systems |
| **CDN** | Static content, media |
| **Message Queue** | Async processing |
| **Object Storage** | Files, images, videos |
| **Search (Elasticsearch)** | Search functionality |
| **WebSocket Server** | Real-time features |

### Database Schema (Brief)

```
Users:     id (PK), name, email, created_at
Posts:     id (PK), user_id (FK), content, created_at
Follows:   follower_id, followee_id, created_at
```

- State SQL vs NoSQL and WHY
- Mention key indexes

---

## Phase 5: Deep Dive (15-20 min)

This is where you differentiate yourself. Pick 2-3 areas to go deep.

### Common Deep Dive Topics

**Data & Storage:**

- Database choice and schema design
- Sharding strategy (shard key, resharding)
- Caching strategy (what to cache, invalidation)
- Hot partition handling

**Scalability:**

- How to handle 10× traffic spike?
- Horizontal scaling strategy
- Read replica and write scaling
- Fan-out on write vs fan-out on read

**Reliability:**

- What happens when X component fails?
- Replication and failover strategy
- Data consistency approach
- Rate limiting and circuit breakers

**Specific Algorithm/Design:**

- News feed ranking algorithm
- URL shortening hash function
- Consistent hashing for distributed cache
- Full-text search indexing

### How to Deep Dive Well

1. **Identify the hardest problem** — "The biggest challenge here is..."
2. **Present options** — "We could use approach A or B"
3. **Discuss trade-offs** — "A gives us X but costs Y"
4. **Choose and justify** — "I'd go with A because..."
5. **Address edge cases** — "For hot users, we'd..."

---

## Phase 6: Wrap-Up (5 min)

### Discuss

- **Bottlenecks**: "The main bottleneck is... we address it by..."
- **Single points of failure**: "If X goes down... we mitigate with..."
- **Monitoring**: "We'd monitor QPS, latency, error rate, queue depth"
- **Future improvements**: "If we had more time, we'd add..."

---

## Common Mistakes to Avoid

| Mistake | Fix |
|---------|-----|
| Jumping to solution immediately | Start with requirements |
| Not discussing trade-offs | Always present alternatives |
| Over-engineering | Start simple, add complexity as needed |
| Ignoring the interviewer | Engage — they may drop hints |
| Not talking about failures | Discuss what happens when things break |
| Going too deep on one topic | Balance breadth and depth |
| Not driving the conversation | You should lead, not the interviewer |
| Saying "I don't know" and stopping | Say "I'd approach it by..." or "My intuition is..." |

---

## Communication Tips

### Start With
>
> "Let me start by understanding the requirements. For [system], the key features I see are..."

### When Estimating
>
> "Let me do a quick estimation. If we have X million DAU, and each user does Y per day..."

### When Designing
>
> "At a high level, I'd structure it like this..."
> "For the database, I'd use X because..."

### When Discussing Trade-offs
>
> "We have two options here. Option A gives us... but costs... Option B gives us... I'd lean toward A because..."

### When You're Unsure
>
> "I'm not 100% sure about the specifics, but my approach would be..."
> "In practice, I would benchmark this, but my estimate is..."

---

## Quick Checklist (Use Before Interview)

- [ ] Can I explain 10 fundamentals topics in 2 minutes each?
- [ ] Can I estimate QPS, storage, bandwidth in under 3 minutes?
- [ ] Do I know when to use SQL vs NoSQL?
- [ ] Can I draw a scalable architecture from scratch?
- [ ] Do I know cache strategies and when to use each?
- [ ] Can I explain consistency models?
- [ ] Do I know at least 15 design problems well?
- [ ] Can I discuss trade-offs for every design decision?
