# Networking Cheatsheet

## Quick Reference

### DNS Resolution

```
Browser → OS Cache → ISP DNS → Root → TLD → Authoritative → IP Address
```

### HTTP Status Codes (Must Know)

- **200** OK | **201** Created | **204** No Content
- **301** Permanent Redirect | **304** Not Modified
- **400** Bad Request | **401** Unauthorized | **403** Forbidden | **404** Not Found | **429** Rate Limited
- **500** Server Error | **502** Bad Gateway | **503** Unavailable

### TCP vs UDP

| | TCP | UDP |
|-|-----|-----|
| Connection | Handshake | None |
| Reliable | ✅ | ❌ |
| Ordered | ✅ | ❌ |
| Use | Web, DB | Stream, Game |

### REST vs gRPC vs GraphQL

| | REST | gRPC | GraphQL |
|-|------|------|---------|
| Format | JSON | Protobuf | JSON |
| Speed | Medium | Fast | Medium |
| Streaming | ❌ | ✅ | ❌ |
| Best for | Public API | Microservices | Flexible queries |

### WebSocket vs Polling

| | Polling | Long Poll | SSE | WebSocket |
|-|---------|-----------|-----|-----------|
| Direction | Client→Server | Client→Server | Server→Client | Both |
| Overhead | High | Medium | Low | Very Low |
| Latency | High | Medium | Low | Very Low |

### Proxy Types

- **Forward Proxy**: Client → Proxy → Server (hides client)
- **Reverse Proxy**: Client → Proxy → Servers (hides servers, load balances)

### CDN Types

- **Pull CDN**: Lazy — fetches on first request, caches
- **Push CDN**: Eager — origin pushes content to edge

### Key Latency Numbers

| Operation | Latency |
|-----------|---------|
| Memory | 100 ns |
| SSD read | 150 μs |
| Same DC round trip | 500 μs |
| HDD seek | 10 ms |
| Cross-continent | 150 ms |

### Resilience Patterns

- **Circuit Breaker**: Stop calling failing services (Closed → Open → Half-Open)
- **Retry + Backoff**: `delay = base * 2^attempt + jitter`
- **Bulkhead**: Isolate thread pools per dependency
- **Timeout**: Always set timeouts on network calls

### System Design Keywords to Drop

- "We'll use **HTTPS** for secure communication"
- "**DNS** resolves the domain to our load balancer IP"
- "A **CDN** serves static assets from edge locations"
- "**WebSockets** for real-time bidirectional communication"
- "**gRPC** for efficient inter-service communication"
- "An **API Gateway** handles routing, auth, and rate limiting"
