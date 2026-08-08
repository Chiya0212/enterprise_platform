"""In-process metrics registry exposed in Prometheus text format.

Kept dependency-free so the container image stays small; swap for
prometheus_client if a multiprocess exporter is required.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict


class MetricsRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: dict[tuple[str, tuple], float] = defaultdict(float)
        self._latencies: list[float] = []
        self.started_at = time.time()

    # ----------------------------------------------------------- recording
    def incr(self, name: str, value: float = 1.0, **labels: str) -> None:
        with self._lock:
            self._counters[(name, tuple(sorted(labels.items())))] += value

    def observe_latency(self, milliseconds: float) -> None:
        with self._lock:
            self._latencies.append(milliseconds)
            if len(self._latencies) > 5000:
                del self._latencies[:-5000]

    # ------------------------------------------------------------ reading
    def snapshot(self) -> dict:
        with self._lock:
            latencies = sorted(self._latencies)
            total = sum(v for (n, _), v in self._counters.items() if n == "http_requests_total")
            errors = sum(
                v for (n, labels), v in self._counters.items()
                if n == "http_requests_total" and dict(labels).get("status", "").startswith(("4", "5"))
            )
        def pct(p: float) -> float:
            if not latencies:
                return 0.0
            index = min(len(latencies) - 1, int(len(latencies) * p))
            return round(latencies[index], 2)

        return {
            "uptime_seconds": round(time.time() - self.started_at, 1),
            "requests_total": int(total),
            "error_rate": round((errors / total * 100) if total else 0.0, 3),
            "avg_response_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
            "p95_response_ms": pct(0.95),
            "p99_response_ms": pct(0.99),
        }

    def prometheus(self) -> str:
        snap = self.snapshot()
        with self._lock:
            counters = dict(self._counters)
        lines = [
            "# HELP app_uptime_seconds Process uptime in seconds.",
            "# TYPE app_uptime_seconds gauge",
            f"app_uptime_seconds {snap['uptime_seconds']}",
            "# HELP http_request_duration_ms Request latency summary.",
            "# TYPE http_request_duration_ms summary",
            f'http_request_duration_ms{{quantile="0.95"}} {snap["p95_response_ms"]}',
            f'http_request_duration_ms{{quantile="0.99"}} {snap["p99_response_ms"]}',
            "# HELP http_requests_total Total HTTP requests.",
            "# TYPE http_requests_total counter",
        ]
        for (name, labels), value in counters.items():
            if name != "http_requests_total":
                continue
            rendered = ",".join(f'{k}="{v}"' for k, v in labels)
            lines.append(f"http_requests_total{{{rendered}}} {int(value)}")
        return "\n".join(lines) + "\n"

    def reset(self) -> None:
        with self._lock:
            self._counters.clear()
            self._latencies.clear()


registry = MetricsRegistry()
