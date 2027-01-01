"""One Uvicorn process per deployment. Never label a raw path or identifier."""
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram

registry = CollectorRegistry()
requests = Counter("forge_http_requests", "Responses at API headers",
                   ["method", "route", "status"], registry=registry)
duration = Histogram("forge_http_request_duration_seconds", "Until response headers",
                     ["route"], buckets=(.001, .005, .01, .025, .05, .1, .25, .5, 1, 2, 5, 15),
                     registry=registry)
active = Gauge("forge_http_requests_in_progress", "API requests before headers", registry=registry)
submissions = Counter("forge_generation_submissions", "POST attempts including replays",
                      ["result"], registry=registry)
insufficient = Counter("forge_credit_reservation_failures", "Insufficient available credits",
                       registry=registry)
for result in ("accepted", "rejected", "error"):
    submissions.labels(result)


def observe(method, route, status, seconds):
    requests.labels(method, route, str(status)).inc()
    duration.labels(route).observe(seconds)
    if method == "POST" and route == "/api/generate":
        result = "accepted" if status == 202 else "error" if status >= 500 else "rejected"
        submissions.labels(result).inc()

security = Counter("forge_security_events", "Security decisions and suspicious activity",
                   ["reason"], registry=registry)
for reason in ("edge_rate", "user_rate", "quota", "limit_unavailable", "waf_block",
               "authentication", "authorization", "hidden_or_missing"):
    security.labels(reason)
