# API Guide

Base URL: `/api/v1/`. Interactive docs at `/api/docs/` (Swagger UI) and `/api/redoc/`.

## Authentication
```bash
curl -X POST http://localhost:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@platform.io","password":"Admin#12345"}'
# -> {"access":"<jwt>","refresh":"<jwt>"}
curl http://localhost:8000/api/v1/auth/me/ -H "Authorization: Bearer <jwt>"
```
Access tokens live 15 minutes; refresh tokens 7 days with rotation.

## Endpoints
| Group | Endpoints |
|---|---|
| Auth | `register/`, `me/`, `token/`, `token/refresh/`, `token/verify/` |
| Commerce | `commerce/products/`, `commerce/categories/`, `commerce/orders/`, `commerce/checkout/` |
| SaaS | `saas/plans/`, `saas/tenants/`, `saas/subscriptions/`, `saas/usage/` |
| Gateway | `gateway/services/`, `gateway/routes/`, `gateway/calls/`, `gateway/breakers/` |
| Analytics | `analytics/events/`, `analytics/kpis/`, `analytics/reports/`, `analytics/funnel/` |
| Ops | `ops/health/`, `ops/summary/`, `ops/audit/` |

Conventions: page-number pagination (`?page=`, 25/page), `?search=` and `?ordering=` on products,
RBAC via roles (`admin`, `manager`, `analyst`, `customer`), throttling 1000/h user and 100/h anon,
per-IP rate limit 100 requests/minute on `/api/*` returning HTTP 429.
