# Portfolio & Career Materials

## Resume bullets
- Built a production-ready Django platform unifying e-commerce, multi-tenant SaaS, an API gateway
  and an analytics pipeline; 85%+ enforced test coverage across unit, integration, e2e and perf suites.
- Implemented CI/CD in GitHub Actions (lint, migration checks, coverage gate, bandit/safety/Trivy)
  with containerised Kubernetes rolling deploys and automated rollback.
- Instrumented the platform with Prometheus metrics, structured JSON logs, health probes,
  Grafana dashboards and SLO alerts; documented p95 latency budgets.
- Hardened the stack with JWT auth, RBAC, hashed API keys, per-IP rate limiting, CSP/HSTS and audit logging.

## Interview talking points
- Why a modular monolith first, and the exact seams that let each module become a microservice.
- Circuit breaker states (closed → open → half-open) and why transports are dependency-injected.
- CQRS-lite analytics: append-only events vs materialised KPI snapshots.
- Zero-downtime migrations: additive change → backfill → cleanup release.
- Rate limiting trade-offs: in-process fixed window vs Redis sliding window across pods.

## Demo script (5 minutes)
1. Landing page and architecture diagram. 2. Store → cart → checkout. 3. Order and audit trail.
4. SaaS workspace provisioning + seat limit error. 5. Gateway health and breaker.
6. Analytics funnel. 7. Swagger UI + JWT call. 8. `/metrics/`, CI workflow, Kubernetes manifests.
