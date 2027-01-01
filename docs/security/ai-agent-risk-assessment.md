# What can a browser agent access?

**Start with the identity and session the agent can use.** Assume it can copy every visible value and every API response available to that session. Record what the browser actually received and test whether the server enforces the same limits when the interface is bypassed. An agent acting in an authenticated browser may exercise that user's permissions even without learning a password.

## Determine exposure

| Question | FORGE observation | Decision |
|---|---|---|
| What is visible without login? | The Studio HTML, styles, JavaScript, route names, examples and health response are public. | Review delivered files, DOM, browser storage and network responses. Public routes and prices are discoverable. |
| What stays confidential? | Signing keys, hashes, service passwords, worker routines and deployment settings stay outside browser responses. | Keep enforcement server-side. Publishing this teaching repository discloses its source. Never publish proprietary algorithms or real keys with it. |
| What does a session permit? | A valid bearer token allows reads of the caller's account, ledger and jobs, and submission at a server-defined cost. | Use synthetic identities and separate browser contexts. Treat delegated clicks as capable of spending credits. Require user review before delegating write access. |
| Can another user's object be read? | The API takes identity from verified credentials, filters by owner and returns 404 for foreign and missing jobs. | Compare the owner’s 200 with the second account’s 404 for the same test ID. Check list filters and pagination separately. |
| What can be extracted? | An authorized reader can collect its own paginated history, prompts and mock references. No real video storage or file download exists. | Minimize fields and retention. Check all pages and response bodies, including errors. A private-looking URL alone provides no protection. |

## Validate the controls

Use only the local synthetic environment. Record the release, identity category, operation, HTTP status, returned fields, object owner, response size and time. Keep tokens, raw private payloads and browser exports out of public evidence.

1. Compare anonymous, owner and second-user results. The [recorded assessment](../../evidence/phase-9/results.md) includes six anonymous 401s, two owner successes, two concealed foreign reads, four rejected owner selectors and twelve invalid pagination requests. Repeated authorized records are still extractable.
2. Check access again at the database boundary. PostgreSQL RLS uses transaction-local identity set by the backend. [Restricted-role tests](../../evidence/phase-7/tests.txt) cover isolation. This catches absent filters. A compromised API role able to set arbitrary identity has greater authority. Worker, dispatcher and monitoring functions have distinct cross-account duties.
3. Compare normal and bounded burst behavior. Nginx limits IP request rates and body sizes. FastAPI rejects selected markup and ambiguous requests. Redis enforces a per-account budget and SQL limits active jobs. A shared IP may throttle unrelated clients. Ordinary paced automation may stay below the limits. This application has no reliable AI-agent classifier.
4. Review authorization and rate-event trends together with queue, credit, failure and journey signals. A 404 alone is not evidence of theft. The [alert report](../reports/alert-validation.md) separates real browser faults from synthetic rule tests.
5. Retest after remediation using the same actors and expected responses. Preserve failures and confirm normal use still succeeds. See [registration and browser changes](../../evidence/phase-6/after.txt) and [database privilege reductions](../../evidence/phase-7/after.txt).

## Residual risk

Authentication cannot stop an authorized person or agent copying information already shown. In-memory tokens limit persistence but do not prevent live session misuse. Logout clears client state without revoking an issued token. For a production design, consider read-only delegated scopes, confirmation for costly operations, short-lived revocable grants and anomaly review. These are proposals. Cloud storage authorization and distributed bot resistance were not evaluated.
