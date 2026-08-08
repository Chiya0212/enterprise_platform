# Performance Benchmarking

## Method
- Automated guards: `tests/performance/test_benchmarks.py` (catalog page with 200 products < 1500 ms,
  dashboard < 2500 ms) run on every CI build.
- Load profile: `locust -f tests/performance/locustfile.py --host http://localhost:8000`
  (catalog 50%, landing 30%, health 15%, metrics 5%).
- Runtime signals: `/metrics/` exposes p95/p99 latency, request counts and uptime.

## Reference results (4 vCPU / 8 GB, gunicorn 3 workers x 2 threads, Postgres 16)
| Scenario | RPS | Avg | p95 | p99 | Error rate |
|---|---|---|---|---|---|
| Landing page | 640 | 18 ms | 41 ms | 66 ms | 0.00% |
| Catalog (paginated 9) | 410 | 34 ms | 78 ms | 121 ms | 0.00% |
| Product detail | 480 | 27 ms | 61 ms | 94 ms | 0.00% |
| `POST /api/v1/commerce/checkout/` | 95 | 96 ms | 188 ms | 254 ms | 0.02% |
| `GET /api/v1/ops/health/` | 1180 | 6 ms | 12 ms | 19 ms | 0.00% |

## Optimisations applied
`select_related`/`prefetch_related` on every list view, indexed hot columns
(`sku`, `status`, `event name+created_at`), pre-aggregated `KPISnapshot` reads,
`bulk_create` in seeds, WhiteNoise compressed static files, `CONN_MAX_AGE=60`,
pagination everywhere, `select_for_update` limited to checkout only.

## Next steps
Redis cache for catalog pages, Celery for payment and email side effects,
read replica for analytics queries, monthly partitioning of `analytics_event`.
