# Automated abuse and information exposure

| Control | Purpose | Remaining risk |
|---|---|---|
| Peer rate buckets | Prevent sustained concentration at one address | Shared gateways can penalize legitimate people. Distributed sources have separate buckets. |
| Verified user counters and active jobs | Bound submissions across addresses and cap one account's outstanding holds | Multiple accounts and fixed-window boundaries |
| Plain-text inspection | Reject selected unsafe content before handlers | Limited rule set and possible rejection of literal code examples |
| RLS, explicit owner filters, fixed response models | Prevent unrelated profile, credit and result reads | A user can save their own responses. Backend identity is trusted. |
| Page validation | Bound individual history queries to 1–100 records, default 20, offset 0–100000 | Repeated legitimate pages can still disclose a user's entire history |
| Rejection counts, queue gauges and structured logs | Detect suspicious volume or service faults | No per-person attribution, automated challenges or account lockout |

No User-Agent is treated as proof of identity. There is no CAPTCHA, fingerprinting, scraping assessment or claim of complete bot detection. The design avoids adding an interactive barrier. Repeated authorization errors need context. A hidden job and missing job intentionally share the same 404.

## Information boundaries

Studio necessarily distributes HTML, CSS, client JavaScript, API paths, validation feedback, polling behavior and the displayed price. The price is observable. The server enforces its value. Password hashes, signed-token secrets, database configuration, worker orchestration, lease fields, raw prompts, idempotency keys and internal pricing decisions stay out of public job responses. A person entering a prompt naturally sees that prompt in their own browser. The service stores it privately in PostgreSQL. It should never contain real confidential data in this demonstration.

Job detail returns the caller's status, times, cost, attempt information, safe failure text and mock reference. History returns scoped ledger effects. There is no file download, prompt listing or bulk export. Static routes are fixed. Obfuscating the browser bundle would add no confidentiality. Review [API exposure](attack-surface.md) and [row security](rls-policy-reference.md) before changing schemas.

## Observability

The bottom three Grafana panels use cumulative forge_security_events_total counters. Each label is chosen from a fixed list. Counters reset on API restart. Compare increases over the same interval, accounting for resets.

- edge_rate measures Nginx limit rejection markers. Nginx writes timestamp, fixed event and status to stdout and sends a fixed syslog marker over UDP 9103 to the API. The receiver counts markers without retaining sender or message data.
- user_rate, quota and limit_unavailable distinguish the user window, active cap and Redis errors.
- waf_block counts inspection decisions. API logs distinguish duplicate_field, encoded_body and active_markup.
- authentication counts 401. authorization counts non-firewall 403. hidden_or_missing counts concealed or missing detail responses. No foreign-resource inference is made.

Rate rejections indicate suspicious volume. They are not proof of automation. Existing request rates and backlog panels supply context. UDP is best effort and unauthenticated. Packet loss, a stale proxy destination after an app replacement or a trusted-network sender can distort totals. Compare proxy JSON events when investigating. No new security alert rules or external notification deliveries were introduced.
