# Local alert catalog

Prometheus evaluates the [exact expressions and labels](../../monitoring/alerts.yml) every five seconds. The condition must remain true for the hold duration. The following thresholds suit a two-slot local simulation with 30–90 second jobs. They are demonstration settings, with no production SLA implied.

| Rule | Condition and hold | Severity | Likely cause and first action |
|---|---|---|---|
| GenerationJourneyFailed | Last check failed, missing result or last completion more than 60 s ago, held 35 s | Critical | Bad asset, wrong origin, authentication failure or probe failure. [Check the failing browser stage](../runbooks/alert-response.md#journey). |
| HighGenerationFailureRate | Estimated failed jobs ≥3 and over 25% of terminal outcomes in 1 min, or estimated submission 5xx ≥3 and over 25% of submission attempts in 1 min. Hold 10 s. | Critical | Simulator faults or server errors. [Separate accepted jobs from entry failures](../runbooks/alert-response.md#generation). |
| WorkerUnavailable | Missing worker pulse or age >12 s for 15 s | Critical | Pool stopped or disconnected. [Check broker and worker](../runbooks/alert-response.md#worker). |
| QueueBacklogGrowing | Redis depth ≥3 for 20 s | Warning | More queued messages than two typical worker slots. [Inspect progress](../runbooks/alert-response.md#queue). |
| OutboxDispatchStalled | Oldest unpublished event >90 s for 20 s | Warning | Broker outage or stalled dispatcher. [Verify claims](../runbooks/alert-response.md#outbox). |
| CreditInvariantViolation | At least one inconsistent account or job across 5 s | Critical | Ledger drift. [Preserve data and investigate](../runbooks/alert-response.md#credits). |
| TelemetryMissing | Failed scrape, unreadable SQL or Redis, missing credit or queue series, absent dispatcher pulse or age >30 s for 20 s | Warning | Failed source, grant, dispatcher or network. [Check visibility](../runbooks/alert-response.md#telemetry). |

The journey delay normally permits another probe before firing. A short deployment interruption can recover first. The rate rule ignores ordinary validation and credit denials. It needs multiple failures so a single failure in a quiet demo should not ordinarily page the operator. Prometheus extrapolates increase, so the threshold is approximate near restarts and scrape gaps. The journey rule covers failures that never produce an API response.

The worker threshold spans several Celery heartbeats. Depth measures sustained excess even if flat. Outbox age exceeds the 30 s claim and a 60 s backoff but repeated legitimate retries can still trigger inspection. A ledger mismatch is already a committed disagreement because the snapshot reads a single transaction. It warrants a short hold. Missing data must be investigated before inferring health.

[Alertmanager configuration](../../monitoring/alertmanager.yml) groups by alert name and severity and retains deduplication state on a volume. Critical groups wait one second and repeat after 30 minutes. Other groups wait five seconds and repeat after two hours. Changes within a group wait up to the next ten-second group interval. Both routes send resolved events to a private webhook. Read the JSON notification events in exporter logs. No external messages are sent.

## Phase 10 security warnings

Both rules use the existing low-cardinality API decision counter. Check TelemetryMissing first. A quiet or absent series cannot establish normal behavior.

| Alert | PromQL | Hold | Response |
|---|---|---|---|
| RepeatedAuthorizationFailures | `sum(increase(forge_security_events_total{reason=~"authorization\|hidden_or_missing"}[1m])) >= 6` | 15 s, warning | [Access triage](../runbooks/security-incident-response.md#access) |
| AbnormalAPIRequestVolume | `sum(increase(forge_security_events_total{reason=~"edge_rate\|user_rate"}[1m])) >= 20` | 15 s, warning | [Volume triage](../runbooks/security-incident-response.md#volume) |

Successful studio polling should generate neither rejection. Six allows occasional stale links and the smoke test's isolated concealed response. Twenty flags a burst comparable to the controlled Phase 9 exercise with 27 edge rejections. These provisional thresholds count decisions across clients. Missing jobs share the concealed response classification. Volume means rejected requests only. Neither rule identifies an attacker.

[Rule tests](../../security/ci/alerts-test.yml) simulate eight concealed responses and thirty rate decisions, check the hold, firing annotations and resolution. Verify actual webhook delivery and threshold tuning with authorized local activity in Phase 12.
