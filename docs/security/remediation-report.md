# Phase 6 remediation and retest

[Findings register](findings-register.md) · [Visual comparison](../../evidence/phase-6/index.html) · [Full results](../reports/phase-6-report.md)

The recorded source and running release were inspected before changing Studio, the API or the proxy. No insecure build was constructed for this comparison.

| ID | Before on src-aa1d3c4e4cff9663 | Change | Retest on src-97f3ac0867d6d2e4 |
|---|---|---|---|
| SEC-02 | GET default, enabled password field without JavaScript | POST fallback, initially disabled fields, handler installed before enablement, CSP denies native form submission | POST and disabled without JavaScript. Normal login and logout passed. |
| SEC-01 | New address 201, duplicate 409 | Generic acknowledgment on both paths. Bound INSERT ignores email conflicts without updating the existing row. Allocate only when inserted. | Both 200 with identical response bodies. Concurrent submissions allocated once. Original password still works. |
| SEC-03 | No CSP on Studio | Restrictive CSP and consistent no-store from Nginx. Preserve nosniff, no-referrer and DENY. | Chrome assets and login passed. HTTP checks confirmed headers on tested successes and errors. The live generation monitor passed. |

## Decisions

Prioritize the form because it handles credentials, even though actual disclosure was not observed. Do not use a failing script to test with secrets. Remove the direct duplicate signal without an external email provider. The user still signs in with their password. Login outcomes and timing leave residual privacy risk. [OWASP authentication guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html) explains the importance of generic responses.

Registration deliberately changes the API contract. A valid request receives HTTP 200 and a generic sign-in instruction. Registration never returns a profile. Fetch the authenticated profile through GET /api/auth/me. The smoke, integration and browser checks were updated. The release manifest distinguishes a legacy rollback target for its smoke test. A rollback to Phase 5 would reintroduce the previous behavior, so prefer a forward fix. No Phase 6 database migration was required.

Additional hardening rejects ambiguous bearer headers in FastAPI and unsupported request media types. The service leaves business conflicts at 409. These changes are preventive controls. No earlier bypass was established. The [API design](api-security.md) and [browser review](frontend-exposure-review.md) describe the limits.
