# Measured control effectiveness

[All scenarios, expected and observed](../../evidence/phase-9/results.md) · [Control matrix](../../evidence/phase-9/matrix.png) · [Outcome chart](../../evidence/phase-9/outcomes.png)

The same protected jobs route admitted all 13 ordinary and paced reads. The burst returned 125 successful responses and 30 HTTP 429 responses. The measured restriction fraction was 30 / 155 = 19.35%. It describes this one sequence, including the configured burst allowance and ongoing replenishment. It does not estimate the percentage of bots stopped. Three later reads succeeded. Faster average burst responses include requests terminated at the proxy.

Public content must reach the browser, which can store it. Pagination bounds one response and still allows a user to collect their own authorized pages. Rate limiting reduces throughput and can impose waiting costs. It cannot distinguish all human and automated clients. Authorization and database row filters remain responsible for deciding which records may leave the service.

Six anonymous private reads produced six 401s. Both foreign detail reads produced 404. Four extra owner selectors and twelve invalid page requests produced 422. Filtering used verified identities. Both user histories contained exactly the expected job references. Two distinct admission controls rejected the sixth active job and the thirteenth generation attempt. A still held 50 credits against 100 total immediately afterward. B could submit independently. After completion A had 50 total and zero held, even after replay. B had 90.

## Telemetry interpretation

The [before](../../evidence/phase-9/before.txt) and [after](../../evidence/phase-9/after.txt) observations bracket the run. Prometheus recorded 30 edge rejections, one user limit, one active quota, one firewall match, six authentication failures and two hidden-or-missing events. Each matches the HTTP classification and [sampled logs](../../evidence/phase-9/logs.txt). Authorization 403 stayed at zero because ownership denials intentionally return 404. The 403 from the inert fixture belongs to the firewall. A monitoring operator cannot infer foreign ownership from a 404 alone.

The jobs list counter increased by 169 and so did the duration count. The harness forwarded 163 of these to FastAPI. Six additional calls occurred in the sampled aggregate, which also includes ongoing synthetic monitoring and scrape-window boundaries. Attribution of each extra call was not established. The mean server duration was 2.457 ms. Client measurements cover different endpoints and include network overhead. The browser journey reported success at both observations. Monitoring counters cannot identify a unique person or establish automation intent.
