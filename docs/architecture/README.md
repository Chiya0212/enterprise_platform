# Architecture

## Layers
1. **Presentation (MVT)** — Django templates + class-based views; no business logic.
2. **Service layer** — `src/<module>/services.py` holds transactions, invariants and errors.
3. **Domain models** — custom QuerySets (`alive()`, `paid()`, `active()`), soft delete, UUID PKs.
4. **Integration** — DRF serializers/viewsets, JWT auth, throttling, OpenAPI schema.
5. **Cross-cutting** — middleware for request IDs, metrics, rate limiting, security headers, tenancy.

## Bounded contexts
| Context | Owns |
|---|---|
| accounts | users, roles, API keys |
| ecommerce | categories, products, carts, orders, payments |
| saas | tenants, memberships, plans, subscriptions, usage |
| gateway | services, routes, upstream calls, circuit breakers |
| analytics | events, KPI snapshots, reports |
| core | audit log, metrics, logging, dashboard aggregation |

Each context is independently deployable: extract the app, point it at its own database,
and register it in the gateway routing table — no view imports cross module boundaries.

## Key decisions (ADR summary)
- **UUID primary keys** for safe cross-service references and non-enumerable URLs.
- **Service layer over fat models** so transactions and errors stay explicit and testable.
- **Injected transports** in the gateway (`GatewayService(transport=...)`) for hermetic tests.
- **CQRS-lite analytics**: append-only events, nightly rollups to `KPISnapshot` for fast reads.
- **Soft delete + audit log** to satisfy enterprise traceability requirements.

## Scaling
Stateless pods behind HPA · PgBouncer and read replicas · Redis cache and Celery for async ·
monthly partitioning of the event table · blue-green deploys with automatic rollback.
