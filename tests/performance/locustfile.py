"""Load profile: `locust -f tests/performance/locustfile.py --host http://localhost:8000`."""
from locust import HttpUser, between, task


class PlatformUser(HttpUser):
    wait_time = between(0.5, 2.5)

    @task(5)
    def browse_catalog(self):
        self.client.get("/shop/")

    @task(3)
    def landing(self):
        self.client.get("/")

    @task(2)
    def health(self):
        self.client.get("/api/v1/ops/health/", name="/api/v1/ops/health")

    @task(1)
    def metrics(self):
        self.client.get("/metrics/")
