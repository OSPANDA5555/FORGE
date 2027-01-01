# Phase 8 evidence index

All times are UTC on 31 December 2026. [Capture timestamps](captures.txt) are from Chrome immediately after screenshots. Test timestamps below refer to events or, where indicated, completion of the source log. The screenshots of text files show wrapped local output. The Grafana screenshot is a direct capture of the authenticated local dashboard. The diagram is a rendered design.

| Evidence and source | UTC | Scenario and expectation | Observation |
|---|---|---|---|
| [Architecture](architecture.png) and [Mermaid](../../docs/security/edge-security.md) | 14:08:55 | Render the boundaries | Rendered proxy, middleware, counter store, accounting, queue and metrics paths |
| [Baseline](before.txt) | 14:01:56 | Previous suites and edge configuration before edits | 69 passed, distributed and browser checks passed, ten concurrent holds accepted up to the credit ceiling |
| [Comparison](compare.png) and [text](compare.txt) | 14:06:31 | Compare both local images offline for configured rate controls | Prior zero zones, new seven zones, existing forwarded-address overwrite retained |
| [Observation](observation.png) and [text](observation.txt) | 14:02:05 | Classify five local inputs without blocking | Three benign inputs allowed, two marked for rejection |
| [Running services](services.png) and [text](services.txt) | 14:06:29 | Verify health, Nginx syntax and API inspection module | Twelve healthy services, valid Nginx, quota five |
| [HTTP decisions](decisions.png), [text](decisions.txt) and [full harness output](edge.txt) | 14:06:09–14:06:49 | Allow legitimate calls, reject excess and recover | Auth 200, submission 202, polling 200, foreign detail 404, inspection 403, edge and quota 429, limiter outage 503, recovery 202 |
| [Security log sample](events.png) and [text](events.txt) | 14:06:10–14:06:46 | Distinguish rejections without secrets | Selected fields only. Identical lines collapsed in this excerpt. Full event lines in edge.txt |
| [Counter sample](metrics.png) and [text](metrics.txt) | 14:06:49 | Match isolated edge and application decisions | 13 edge, one user rate, one quota, two inspection, one outage, one hidden detail and 21 authentication events |
| [Demo burst](demo.png) and [text](demo.txt) | 14:06:31–14:06:34 | Populate live metrics and confirm cooldown | Five edge rejections among 14 incomplete forms, then normal 422 validation |
| [Live Grafana](grafana.png) | 14:07:20 | View security panels for the persistent demo | Five edge rejections and one firewall decision. Isolated quota events belong to a different project. The window includes a transient failed journey around deployment. |
| [Tests](pytest.txt) | 14:04:35 log completion | Recheck previous behavior and concurrent admission | 74 passed including Redis ACL, concurrent window and quota assertions |
| [Regression](regression.png) and [text](regression.txt) | 14:04:42–14:07:12 log completions | Verify workers, settlement, private services and monitoring | Four distributed settlements and three releases, one live smoke settlement, 39 dashboard queries and browser checks passed |
| [Historical drills](drills.txt) | Event timestamps in file | Detect the earlier broken frontend scenario and verify release and data recovery | See [report](../../docs/reports/phase-8-report.md) |

The full disposable edge harness contains the sanitized fields chosen by the script, without HTTP headers or bodies. It does not contain the complete private service logs. Synthetic test fixtures and different rate-zone occupancy explain why the demo and disposable projects have different counts.
