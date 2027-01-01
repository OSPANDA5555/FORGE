# Reading the dashboard

Use Grafana Explore with FORGE Prometheus. Each block is an independent query. [Versioned panels](../../monitoring/dashboards/overview.json) contain all expressions. The [live query transcript](../../evidence/phase-5/retest-queries.txt) records the number of finite samples returned for each one. An empty time window can be valid.

### API requests per second

```promql
sum(rate(forge_http_requests_total{route!="/ready"}[1m]))
```

### Server errors as a percentage

```promql
100 * (sum(rate(forge_http_requests_total{route!="/ready",status=~"5.."}[1m])) or 0 * sum(rate(forge_http_requests_total{route!="/ready"}[1m]))) / (sum(rate(forge_http_requests_total{route!="/ready"}[1m])) > 0)
```

An untouched 5xx label does not exist yet. The fallback derives zero errors only where the request counter exists and traffic is positive. A zero denominator filters the result. Read alongside target health. The API excludes Nginx-only responses and the panels exclude readiness calls.

### P95 API latency in seconds

```promql
histogram_quantile(0.95, sum by (le) (rate(forge_http_request_duration_seconds_bucket{route!="/ready"}[1m])))
```

Use 0.50 and 0.99 for the other percentiles. Quantiles interpolate within bucket boundaries. P95 estimates the time within which 95 percent of observations returned headers. Never average replica percentiles.

### Failed percentage of terminal jobs

```promql
100 * rate(forge_jobs_failed_total[1m]) / ((rate(forge_jobs_completed_total[1m]) + rate(forge_jobs_failed_total[1m])) > 0)
```

### Message depth and SQL backlog

```promql
forge_queue_depth
```

```promql
forge_outbox_pending
```

```promql
forge_outbox_oldest_event_age_seconds
```

### At least one worker reporting

```promql
forge_worker_heartbeat_age_seconds <= bool 12
```

One means recently seen, zero means stale. Missing stays unknown on graphs. The alert also evaluates absent(). The dashboard plots the underlying age to show degradation.

### Windows and limitations

A minute usually covers twelve five-second scrapes. rate estimates the average per second over that range and needs at least two observations. Rate each counter before summing so that resets are handled individually. Multiply by 60 for per-minute displays. Short windows expose bursts and fluctuate more. Long windows smooth bursts and delay recovery. increase extrapolates to the boundaries, so fractional values are expected. Use durable counts or logs for exact arithmetic. Histograms with no observations yield unavailable percentiles. SQL and Redis are sampled independently and can disagree briefly.
