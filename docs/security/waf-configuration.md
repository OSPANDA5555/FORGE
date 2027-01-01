# Application request firewall

FORGE uses a narrow, source-controlled inspection layer in [guard.py](../../backend/app/guard.py), called by [the middleware](../../backend/app/main.py) before route handlers. It runs in the pinned Python API image with FastAPI 0.170.2 and Starlette 1.11.2. Nginx 1.30.9 remains the HTTP proxy. No ModSecurity engine or OWASP CRS ruleset was installed.

The local application accepts three JSON writes and fixed read routes. Inspecting decoded JSON here allows duplicate-field checks before a parser silently chooses a value and lets the password field stay opaque. No extra external service receives credentials or prompts. This design requires maintaining rules whenever routes change. The API process still spends time receiving and inspecting bodies. It lacks the broader coverage and independent failure boundary of a managed WAF.

| Decision | Input and scope | Action |
|---|---|---|
| encoded_body | API Content-Encoding other than identity | Reject unsupported encoded content |
| duplicate_field | Repeated JSON property in any object in a supported POST | Reject ambiguous input |
| active_markup | Decoded query keys and values, prompt or email containing selected active tags or inline event attributes | Reject as outside the plain-text contract |

Each matched rule returns generic JSON 403 and increments waf_block. The log carries a fixed rule name. HTTP media types and ordinary malformed JSON remain under FastAPI validation. SQL uses bound parameters. Studio renders user content as text. Keep those controls even when a firewall is present.

## Detection before blocking and false positives

[Offline classification](../../evidence/phase-8/observation.txt) ran before the middleware was connected. Five fixtures covered punctuation, ordinary use of the word script, a literal tag in a password, an inert empty tag in a prompt, and duplicate JSON fields. Only the last two matched. The running stack then verified ordinary login, generation, monitoring, job polling and rejection. The [integration output](../../evidence/phase-8/edge.txt) records actual statuses.

No observed legitimate fixture required a rule exception. Literal examples of executable tags in an educational prompt could be blocked. This is a known tradeoff of treating prompts as plain text. Reproduce any new false positive with a fictional, minimal fixture, add a matching acceptance test and a paired rejection test, and narrow only the relevant field or condition. Never log the original body for tuning.

There is no generic SQL signature engine, comprehensive encoding normalization, malware scan or external rule feed. Changes require application review and deployment.
