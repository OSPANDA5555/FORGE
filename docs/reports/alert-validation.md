# Local alert validation

**Five-minute objective met in both recorded Phase 5 trials.** The controlled fault changed only the Generate destination to `http://localhost:8000/api`. A fresh Chromium session signs in, submits and retrieves the returned job under the same identity. Its origin restriction prevents the wrong destination receiving credentials. It tests tracking through the browser, not terminal settlement. API liveness alone stayed green.

## Operational evidence

On 30 December 2026 UTC the [first exercise](../../evidence/phase-5/scenarios.txt) and [repeat](../../evidence/phase-5/repeat.txt) measured the following. Start is the beginning of the proxy switch. Firing and inactive are observations by polling, not exact engine transition times.

| Event | First | Repeat |
|---|---|---|
| Fault introduction started | 17:14:50.517 | 17:23:33.198 |
| Fault served, health 200 | 17:14:56.341 | 17:23:39.005 |
| Journey failure detected | 17:15:17.486 | 17:23:51.157 |
| Firing observed | 17:15:58.841 | 17:24:26.459 |
| Working asset restored | 17:16:20.794 | 17:24:50.335 |
| Alert inactive | 17:16:44.000 | 17:25:11.470 |
| Switch through firing | 68.33 s | 53.26 s |

The same disposable deployment exercised three more operational rules. [Prometheus and webhook timestamps](../../evidence/phase-5/timings.txt) show firing and resolution. WorkerUnavailable saw a stale heartbeat after a controlled stop. QueueBacklogGrowing saw four messages above the threshold of three. HighGenerationFailureRate saw four controlled terminal failures and releases. Each recovered. See [screenshots](../../evidence/phase-5/README.md) and [full timing table](phase-5-report.md). The local receiver records delivery, not human acknowledgment.

## Current security rules

Run `sh scripts/security-check.sh repository` with the documented tools. [Direct promtool output](../../evidence/monitoring/rules.txt) covers all nine rule definitions and the [two synthetic series tests](../../security/ci/alerts-test.yml). Both checks expect absence at 70 seconds, firing at 85 seconds and absence at 135 seconds. The [real counter samples](../../evidence/phase-8/metrics.txt) establish label availability. Synthetic rule tests do not prove live delivery to a security analyst.

- RepeatedAuthorizationFailures needs at least six authorization or concealed-object events over one minute, sustained 15 seconds. A missing object can have an innocent explanation.
- AbnormalAPIRequestVolume needs at least twenty edge or account rate rejections over one minute, sustained 15 seconds. It detects rejections, not all traffic spikes.

[Prometheus](../../monitoring/prometheus.yml) scrapes every five seconds. [Rules](../../monitoring/alerts.yml) hold the journey failure for 35 seconds. [Alertmanager](../../monitoring/alertmanager.yml) groups local webhook notifications and sends resolutions. [Grafana](../../monitoring/dashboards/overview.json) visualizes the signals. The [operational](../runbooks/alert-response.md) and [security](../runbooks/security-incident-response.md) procedures cover triage.

## Final revalidation · 1 January 2027 UTC

**PASS · 59.780 seconds to observed firing** on the cached Phase 10 runtime. [Observation log](../../evidence/monitoring/journey.txt) and [ordinary deployment checks](../../evidence/monitoring/live.txt) are separate. The disposable project used generated credentials, isolated volumes, test-mode job timing and the actual browser probe. Only its proxy received an override for a temporary copy of studio.js. The ordinary demo was never switched.

| UTC | Observation |
|---|---|
| 09:04:01.840 | Healthy journey, no matching alert |
| 09:04:01.847 | Injected wrong destination into temporary asset |
| 09:04:02.853 | Proxy served the changed asset |
| 09:04:27.001 | First observed failed journey, 25.154 s after injection |
| 09:05:01.629 | Alert firing with application liveness OK |
| 09:05:02.429 | Local receiver recorded firing |
| 09:05:13.635 | Restored original bytes |
| 09:05:21.711 | Byte comparison, journey success and inactive alert confirmed |
| 09:05:22.431 | Receiver recorded resolution |

The daemon was stopped at first. After startup an [interrupted trial](../../evidence/monitoring/interrupted.txt) observed firing but a dropped connection prevented verification of recovery. The observer now retries transient disconnects within the original deadline. The repeat recorded a disconnect during restoration and verified recovery on subsequent polls. Receiver times come from separate service logs. No refund behavior was injected.

For reproduction, first run setup under the default project name forge with matching cached tags listed in [the override](../../load_tests/local.yaml). Use local Docker with loopback ports 18112, 13112 and 19111 free. Stop any performance lab. From the repository root run `python3 -u scripts/journey-drill.py`. This creates and removes a unique disposable project. It never builds images. If release tags differ, review the exact image IDs before using the override. See [source](../../scripts/journey-drill.py).
