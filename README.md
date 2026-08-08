# Enterprise Platform (Django)

Production-ready enterprise application combining **all five project options in one platform**:

| Module | Path | What it does |
|---|---|---|
| E-Commerce | `/shop/` | catalog, cart, checkout, payments, orders |
| Multi-tenant SaaS | `/saas/` | tenants, plans, subscriptions, seats, metered usage |
| API Gateway | `/gateway/` | service registry, routing table, circuit breakers, upstream telemetry |
| Analytics | `/analytics/` | event pipeline, KPI rollups, funnels, charts |
| DevOps control plane | `/dashboard/` | live performance, CI/CD, security and business KPIs |

Stack: Django (MVT + class-based views), Django REST Framework, OpenAPI/Swagger, PostgreSQL,
Bootstrap 5 + custom animated design system, Docker, Kubernetes, GitHub Actions, Prometheus/Grafana.

## Quick start (SQLite, 60 seconds)

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
export SECRET_KEY=dev-secret DEBUG=True              # Windows: set SECRET_KEY=dev-secret
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open http://localhost:8000 — demo login `admin@platform.io` / `Admin#12345`.

## Docker (Postgres + Prometheus + Grafana)

```bash
docker compose -f docker/docker-compose.yml up -d --build
```

## Kubernetes

```bash
kubectl apply -k kubernetes/
```

## Tests & coverage

```bash
pytest            # unit + integration + e2e + performance, coverage gate 85%
```

## API documentation

- Swagger UI: `/api/docs/`
- ReDoc: `/api/redoc/`
- OpenAPI schema: `/api/schema/`
- Auth: `POST /api/v1/auth/token/` (JWT access + refresh)

## Layout

```
config/        settings, urls, wsgi/asgi
src/           core, accounts, ecommerce, saas, gateway, analytics (models, services, views, api)
templates/     MVT templates (animated Bootstrap 5)
static/        design system CSS + progressive-enhancement JS
tests/         unit, integration, e2e, performance
docker/ kubernetes/ .github/ monitoring/ security/ performance/ docs/ scripts/
```

Docs: [architecture](docs/architecture/README.md) · [deployment](docs/deployment/README.md) ·
[API](docs/api/README.md) · [user guide](docs/user/README.md) ·
[security report](security/SECURITY_REPORT.md) · [benchmarks](performance/BENCHMARKS.md)

MIT licensed. See `CHANGELOG.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`.
