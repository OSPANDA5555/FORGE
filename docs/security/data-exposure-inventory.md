# Exposure inventory

[Classification diagram](../../evidence/phase-9/exposure.png) · [Measured request rows](../../evidence/phase-9/measurements.csv)

| Class | Asset and audience | Observed boundary |
|---|---|---|
| Intentionally public | Root, health, Studio, JavaScript and CSS. Browser users can inspect route names, displayed controls and client polling logic. | All six GETs returned 200, totaling 15,088 body bytes. Studio HTML was 3,966 bytes and studio.js 6,479 bytes. |
| Intentionally public | Generic HTTP errors and cooldown instructions | Tested errors returned nested status and message only. Retry-After exposes timing on 429. No private record returned. |
| Authenticated user-owned | Profile, credit totals, job list and detail, mock references, credit history | Anonymous requests for these resources failed with 401. User A saw five jobs and eleven ledger entries. B saw one and three. |
| Authenticated application information | Numeric price | Requires a valid token. A user can learn and share the price. Server code sets costs. |
| Restricted operational | Readiness, internal metrics, dispatcher, worker, recovery and operator dashboards | Both accounts received 404 on public readiness and metrics. No operational action was invoked. Existing role and route tests cover mutation restrictions. Grafana requires separate operator authentication. |
| Confidential implementation and private inputs | Server pricing enforcement, SQL, service secrets, verifier hashes, raw prompts, lease tokens, account identifiers and internal configuration | The job and ledger allowlists exclude these fields. The submitter sees their own input. Application secrets must remain private on the host. |

Job responses include ID, status, cost, timestamps, attempt count, safe failure text and a mock reference. No actual downloadable video exists. Ledger entries contain kind, related job, balance and reservation changes and timestamp. These fields support status display and transaction review. Neither user can specify an account in the credit history query. The tests reject an extra owner selector and compare the resulting ledger job IDs with the complete expected set for each account.

The A jobs default page was 1,746 bytes and the A credit page 1,606 bytes. A one-job page was 350 bytes. The source limits both lists to 20 by default, 1–100 per page and offsets 0–100000. Invalid bounds were rejected. No dataset larger than 100 was created, so the test demonstrates parameter enforcement and small-page slicing. No bulk export operation appears in the registered API contract. No unnecessary private field was identified in this scope.
