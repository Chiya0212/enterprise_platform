# Deployment

## Environments
| Env | Database | URL |
|---|---|---|
| local | SQLite or compose Postgres | http://localhost:8000 |
| staging | managed Postgres | https://staging.platform.example.com |
| production | Postgres primary + replica | https://platform.example.com |

## Required environment variables
See `.env.example`: `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`,
`DATABASE_URL`, `LOG_LEVEL`, `RATE_LIMIT_REQUESTS`, `JWT_ACCESS_MINUTES`.

## Container
```bash
docker build -f docker/Dockerfile -t enterprise-platform:1.0.0 .
docker run -p 8000:8000 -e SECRET_KEY=... -e DATABASE_URL=... enterprise-platform:1.0.0
```
Multi-stage build, non-root user (uid 10001), healthcheck on `/health/`, static files
served by WhiteNoise with compressed manifest storage.

## Kubernetes
```bash
kubectl apply -k kubernetes/
kubectl -n platform rollout status deployment/platform-web
```
Includes namespace, ConfigMap/Secret, Deployment (rolling update, probes, resource limits),
Service, TLS Ingress with rate limiting, HPA (3–12 pods at 70% CPU), migration Job and
nightly KPI CronJob.

## Migrations & versioning
- Every schema change ships a numbered migration; `makemigrations --check` runs in CI.
- Migrations run as a pre-deploy Job so pods never start against an older schema.
- Changes must be backwards compatible for one release (add column → backfill → drop later).

## Rollback
`kubectl -n platform rollout undo deployment/platform-web` (also automated in `cd.yml`).
