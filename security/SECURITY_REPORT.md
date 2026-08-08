# Security Implementation Report

## Authentication & authorization
- Email-first custom user model; PBKDF2 password hashing; min length 10 with similarity,
  common-password and numeric validators.
- JWT access (15 min) + refresh (7 days, rotating) for APIs; session auth for MVT pages.
- RBAC via `User.role` and `RolePermission`; object-level `IsOwnerOrAdmin`.
- API keys hashed at rest, only prefix stored in clear, revocable per key.

## Transport & headers
HTTPS redirect, HSTS (1 year, preload, subdomains), secure/HttpOnly cookies in production,
CSP, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, referrer policy,
Permissions-Policy, COOP. Ingress terminates TLS 1.3 and enforces SSL redirect.

## Abuse prevention
Per-IP fixed-window rate limiting (100 req/min) on `/api/*` returning 429, DRF throttles
(1000/h user, 100/h anon), and ingress-level `limit-rps: 50`.

## Data protection & auditing
UUID primary keys, soft delete, append-only `AuditLog` (actor, action, resource, IP, payload),
structured JSON logs without secrets, secrets injected from Kubernetes Secrets/env only.

## Supply chain & CI
`bandit -r src -ll`, `safety check`, Trivy image scan (HIGH/CRITICAL), pinned requirements,
non-root container (uid 10001), dropped capabilities, `runAsNonRoot`.

## OWASP Top 10 coverage
| Risk | Mitigation |
|---|---|
| Broken access control | RBAC classes, queryset scoping per user/tenant, tested in `tests/integration` |
| Cryptographic failures | TLS 1.3, hashed passwords and API keys, secure cookies |
| Injection | Django ORM parameterisation, DRF serializer validation, template auto-escaping |
| Insecure design | Service layer invariants, atomic transactions, circuit breakers |
| Misconfiguration | `check --deploy` in CI, env-driven settings, DEBUG off by default in prod |
| Vulnerable components | pinned deps, safety + Trivy in CI |
| Auth failures | JWT rotation, throttling, MFA flag, audit trail |
| Integrity failures | signed images by digest, migrations gated in CI |
| Logging gaps | JSON logs, request IDs, Prometheus metrics, SLO alerts |
| SSRF | gateway calls restricted to registered upstreams with timeouts |

## Residual risks / roadmap
Add WAF + DDoS edge protection, move to sealed secrets, enable MFA enforcement,
add Redis-backed distributed rate limiting for multi-pod accuracy.
