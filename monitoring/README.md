# Monitoring

- `/metrics/` exposes Prometheus text format (requests, latency quantiles, uptime).
- `/health/` is the liveness/readiness probe and includes a database check.
- Application logs are structured JSON (`logs/app.log`) ready for Loki/ELK ingestion.
- Prometheus scrape config: `monitoring/prometheus/prometheus.yml`; SLO alerts in `alerts.yml`.
- Grafana dashboard JSON: `monitoring/grafana/platform-dashboard.json`.

Local stack: `docker compose -f docker/docker-compose.yml up -d` then open
Grafana on :3000 (admin/admin) and Prometheus on :9090.
