# Studio exposure review

The source review covered index.html, style.css, status.js and studio.js. Chrome loaded the real Studio through the local proxy before and after deployment. Each deployed asset was compared with its repository file. The check recorded methods, paths, response statuses and selected policy headers. No passwords, tokens, raw request bodies or private headers were saved.

## Public and private information

- The application name, example email placeholder, example scene, simulated processing range, API paths and public status indicator are intentional. The generation cost is a server-provided quote. The backend determines and reserves the charge.
- The user can view their own email, available credits, job state and mock results. The API omits prompt text from job views. The frontend renders values with textContent and constructed DOM elements. No browser-side database access, role grant, ledger mutation or worker execution exists.
- The reviewed files contain no proprietary prompt or configured service credential. A targeted pattern check and direct comparison against configured values in the infrastructure check found no matching secrets, database URLs or broker addresses. These checks do not prove that all future builds will be clean.
- The browser loaded same-origin assets, health, authentication, generation-cost, credits and history. The dedicated Chromium monitor exercises submission and receipt tracking. No external destination is required.

## Browser controls

Before remediation Chrome reported no CSP. With JavaScript disabled, the password field was enabled and the form defaulted to GET. No credentials were submitted under those conditions. Afterward the controls are disabled until the JavaScript handler is installed. The fallback method is POST and the proxy blocks native form submissions with form-action 'none'. Normal sign-in and generation use same-origin fetch. A restrictive CSP also limits scripts, styles, images and connections to the same origin, denies frames, objects and base changes, and sets a deny-by-default policy. It does not prevent every error in trusted JavaScript.

Nginx adds nosniff, DENY, no-referrer and no-store, including tested error responses. No cross-origin read grant was observed. Cross-origin preflight was denied. A browser does not automatically attach the Studio bearer header to an unrelated form submission. This reduces conventional cookie-based CSRF exposure for authenticated actions. Public registration and login still require validation. CORS is not authorization. Reassess CSRF defenses and Secure, HttpOnly and SameSite attributes before using cookie authentication. Separate Grafana session cookies are outside the Studio token model.

Bearer tokens stay in page memory. The checks observed empty local and session storage, no Studio cookies and a signed-out reload. Browser extensions, compromised same-origin code and copied tokens remain risks. Local HTTP is restricted to a trusted development host. A production deployment would require HTTPS across the client boundary, secure upstream trust configuration and a reviewed HSTS rollout after TLS is reliable.

[Before](../../evidence/phase-6/before.txt) · [After](../../evidence/phase-6/after.txt) · [HTTP results](../../evidence/phase-6/http.txt) · [MDN form defaults](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/form) · [OWASP CSP guidance](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html)
