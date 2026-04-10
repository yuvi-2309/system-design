# Networking Concepts

## 1. The OSI Model & TCP/IP Stack

### OSI 7 Layers (Top to Bottom)

| Layer | Name | Protocol Examples | Role |
|-------|------|-------------------|------|
| 7 | Application | HTTP, FTP, DNS, SMTP | User-facing protocols |
| 6 | Presentation | SSL/TLS, JPEG, JSON | Data format & encryption |
| 5 | Session | NetBIOS, RPC | Connection management |
| 4 | Transport | TCP, UDP | Reliable/unreliable delivery |
| 3 | Network | IP, ICMP | Routing & addressing |
| 2 | Data Link | Ethernet, Wi-Fi | Frame delivery |
| 1 | Physical | Cables, Radio | Raw bit transmission |

### TCP/IP 4-Layer Model

```
Application    →  HTTP, DNS, FTP
Transport      →  TCP, UDP
Internet       →  IP, ICMP
Network Access →  Ethernet, Wi-Fi
```

---

## 2. DNS (Domain Name System)

### What It Does

Translates human-readable domain names (e.g., `google.com`) to IP addresses (e.g., `142.250.80.46`).

### DNS Resolution Flow

```
Browser Cache → OS Cache → Router Cache → ISP DNS → Root DNS → TLD DNS → Authoritative DNS
```

### Step-by-Step

1. **Browser cache** — Checks local cache first
2. **OS resolver cache** — Checks system-level cache
3. **Recursive resolver** (ISP) — Queries on your behalf
4. **Root nameserver** — Directs to TLD server (`.com`, `.org`)
5. **TLD nameserver** — Directs to authoritative server
6. **Authoritative nameserver** — Returns the actual IP

### DNS Record Types

| Type | Purpose | Example |
|------|---------|---------|
| **A** | Domain → IPv4 | `google.com → 142.250.80.46` |
| **AAAA** | Domain → IPv6 | `google.com → 2607:f8b0::` |
| **CNAME** | Alias → another domain | `www.google.com → google.com` |
| **MX** | Mail server | `google.com → smtp.google.com` |
| **NS** | Nameserver | `google.com → ns1.google.com` |
| **TXT** | Text records | SPF, DKIM verification |

### TTL (Time To Live)

- Tells caches how long to store the record
- Short TTL (60s) = faster failover, more DNS queries
- Long TTL (86400s) = fewer queries, slower updates

---

## 3. HTTP / HTTPS

### HTTP Methods

| Method | Purpose | Idempotent | Safe |
|--------|---------|------------|------|
| GET | Read resource | ✅ | ✅ |
| POST | Create resource | ❌ | ❌ |
| PUT | Replace resource | ✅ | ❌ |
| PATCH | Partial update | ❌ | ❌ |
| DELETE | Remove resource | ✅ | ❌ |

### HTTP Status Codes

| Range | Category | Common Codes |
|-------|----------|-------------|
| 1xx | Informational | 101 Switching Protocols |
| 2xx | Success | 200 OK, 201 Created, 204 No Content |
| 3xx | Redirection | 301 Moved Permanently, 302 Found, 304 Not Modified |
| 4xx | Client Error | 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 429 Too Many Requests |
| 5xx | Server Error | 500 Internal Server Error, 502 Bad Gateway, 503 Service Unavailable |

### HTTP/1.1 vs HTTP/2 vs HTTP/3

| Feature | HTTP/1.1 | HTTP/2 | HTTP/3 |
|---------|----------|--------|--------|
| Protocol | TCP | TCP | QUIC (UDP) |
| Multiplexing | ❌ (one req/conn) | ✅ | ✅ |
| Header compression | ❌ | HPACK | QPACK |
| Server push | ❌ | ✅ | ✅ |
| Head-of-line blocking | TCP + HTTP | TCP only | ❌ |

### HTTPS (TLS Handshake)

```
Client                              Server
  |--- ClientHello (supported ciphers) --->|
  |<-- ServerHello (chosen cipher + cert) --|
  |--- Verify cert, send pre-master key --->|
  |<-- Both derive session key ------------>|
  |=== Encrypted communication begins ====>|
```

---

## 4. TCP vs UDP

### TCP (Transmission Control Protocol)

- **Connection-oriented** — 3-way handshake (SYN → SYN-ACK → ACK)
- **Reliable** — Guarantees delivery, ordering, retransmission
- **Flow control** — Sliding window mechanism
- **Congestion control** — Slow start, congestion avoidance
- **Use cases**: HTTP, file transfer, email, database connections

### UDP (User Datagram Protocol)

- **Connectionless** — No handshake
- **Unreliable** — No delivery guarantee, no ordering
- **Fast** — Lower latency, less overhead
- **Use cases**: Video streaming, gaming, DNS queries, VoIP

### Comparison

| Feature | TCP | UDP |
|---------|-----|-----|
| Connection | 3-way handshake | None |
| Reliability | Guaranteed | Best-effort |
| Ordering | Guaranteed | Not guaranteed |
| Speed | Slower | Faster |
| Overhead | 20+ bytes header | 8 bytes header |
| Use case | Web, email, files | Streaming, gaming, DNS |

---

## 5. WebSockets

### What It Is

Full-duplex, persistent communication channel over a single TCP connection. Unlike HTTP (request-response), both client and server can send messages at any time.

### How It Works

```
Client                           Server
  |--- HTTP GET (Upgrade: websocket) --->|
  |<-- HTTP 101 Switching Protocols -----|
  |<========= Bidirectional ===========>|
  |         (frames, not requests)       |
```

### When to Use WebSockets

| Use Case | Why |
|----------|-----|
| Chat applications | Real-time message delivery |
| Live notifications | Server push without polling |
| Gaming | Low-latency bidirectional |
| Stock tickers | Real-time price updates |
| Collaborative editing | Multi-user sync |

### WebSocket vs Alternatives

| Technique | Direction | Overhead | Latency |
|-----------|-----------|----------|---------|
| HTTP Polling | Client → Server | High (repeated requests) | High |
| Long Polling | Client → Server | Medium | Medium |
| SSE (Server-Sent Events) | Server → Client only | Low | Low |
| **WebSocket** | Bidirectional | Very low | Very low |

---

## 6. REST vs RPC vs GraphQL

### REST (Representational State Transfer)

- **Resource-oriented**: URLs represent resources (`/users/123`)
- **Stateless**: Each request contains all needed info
- **Standard methods**: GET, POST, PUT, DELETE
- **Pros**: Simple, cacheable, widely supported
- **Cons**: Over-fetching, under-fetching, multiple round trips

### RPC (Remote Procedure Call) / gRPC

- **Action-oriented**: Call remote functions (`getUserById(123)`)
- **Protocol Buffers** (gRPC): Binary serialization, schema-defined
- **HTTP/2**: Multiplexed, bidirectional streaming
- **Pros**: Fast, type-safe, streaming support
- **Cons**: Harder to debug, less human-readable

### GraphQL

- **Query language**: Client specifies exact data needed
- **Single endpoint**: `/graphql`
- **Pros**: No over/under-fetching, self-documenting
- **Cons**: Complexity, caching harder, N+1 query problem

### When to Use What

| API Style | Best For |
|-----------|----------|
| REST | Public APIs, CRUD operations, simple services |
| gRPC | Microservice-to-microservice, low latency, streaming |
| GraphQL | Complex data requirements, mobile apps, flexible frontends |

---

## 7. CDN (Content Delivery Network)

### What It Does

Distributes content to edge servers worldwide so users get data from the nearest server.

### How It Works

```
User (India) → Edge Server (Mumbai) → [Cache HIT] → Response
                                     → [Cache MISS] → Origin Server (US) → Cache + Response
```

### CDN Types

| Type | Caches | Example |
|------|--------|---------|
| **Pull CDN** | On first request (lazy) | CloudFront, Cloudflare |
| **Push CDN** | Upfront by origin | Manual upload to CDN |

### What CDNs Cache

- Static assets (images, CSS, JS)
- Video content
- API responses (with proper cache headers)
- HTML pages (for static sites)

### Key Concepts

- **PoP (Point of Presence)** — Edge server location
- **Cache invalidation** — Purging stale content (TTL, versioned URLs)
- **Origin shield** — Middle-tier cache to reduce origin load

---

## 8. Proxies

### Forward Proxy

```
Client → Forward Proxy → Internet → Server
```

- Hides client identity
- Filtering, caching, access control
- Example: Corporate proxy, VPN

### Reverse Proxy

```
Client → Internet → Reverse Proxy → Server(s)
```

- Hides server identity
- Load balancing, SSL termination, caching, rate limiting
- Example: Nginx, HAProxy, AWS ALB

---

## 9. Key Numbers Every Engineer Should Know

### Latency Numbers (Approximate)

| Operation | Time |
|-----------|------|
| L1 cache reference | 0.5 ns |
| L2 cache reference | 7 ns |
| Main memory reference | 100 ns |
| SSD random read | 150 μs |
| HDD random read | 10 ms |
| Send 1 KB over 1 Gbps network | 10 μs |
| Round trip within same datacenter | 500 μs |
| Round trip CA → Netherlands | 150 ms |

### Throughput Numbers

| Medium | Throughput |
|--------|-----------|
| HDD sequential read | 100 MB/s |
| SSD sequential read | 500 MB/s - 3 GB/s |
| 1 Gbps network | 125 MB/s |
| 10 Gbps network | 1.25 GB/s |

### Powers of Two

| Power | Exact | Approx |
|-------|-------|--------|
| 2^10 | 1,024 | ~1 thousand (1 KB) |
| 2^20 | 1,048,576 | ~1 million (1 MB) |
| 2^30 | 1,073,741,824 | ~1 billion (1 GB) |
| 2^40 | | ~1 trillion (1 TB) |
