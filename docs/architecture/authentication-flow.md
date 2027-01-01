# Authentication and authorization

```mermaid
sequenceDiagram
    participant B as Studio
    participant A as FastAPI
    participant D as PostgreSQL
    B->>A: Register email and password
    A->>A: Validate, hash with Argon2id, generate UUID
    A->>D: Set local owner, insert user if new, allocate only on insert
    D-->>A: Commit or roll back
    A-->>B: 200 acknowledgment for both new and duplicate
    B->>A: Login
    A->>D: Exact email lookup through login_record
    D-->>A: UUID and hash, or no row
    A->>A: Verify real or dummy hash
    A-->>B: Signed access token or 401
    B->>A: Bearer token and requested resource
    A->>A: Verify signature, claims and expiry
    A->>D: Load current role under verified UUID
    A->>D: New scoped transaction and owner-filtered read
    D-->>A: Visible rows
    A-->>B: Public fields or uniform 404 for hidden job
```

**Authentication** establishes who is calling. **Authorization** decides what that caller can do. **RBAC** checks an assigned role such as admin. **Object-level access control** checks whether this caller owns this particular record. A valid token does not grant access to other accounts.

Registration accepts exactly email and password. The database default is user. The runtime cannot insert or update role. The admin dependency reads the role from PostgreSQL and is exercised through a test-only route. There is no public admin interface. Unknown accounts and wrong passwords share a 401, with a dummy hash for absent accounts. Valid registration returns a neutral 200 acknowledgment for both new and existing addresses. Subsequent login can still indirectly reveal availability.

Passwords use argon2-cffi's Argon2id defaults with per-hash salts. PyJWT issues HS256 tokens for 15 minutes with issuer forge, audience studio, subject UUID, issued-at and expiry. Decode pins HS256 and checks required claims. No role or password goes in the token. Startup requires 64 lowercase hex characters and rejects low-diversity or repeated-half keys. Generate random keys with the setup script. Format checks cannot prove randomness.

The studio holds the bearer token in a closure, sends it in a header and clears it on logout, page exit or protected 401. No browser storage or cookies are used. Expiry is checked on requests. An idle dashboard can display the prior snapshot until interaction or logout. Logout does not revoke a copied token. XSS could still use the active session. There is no refresh, revocation, MFA, rate limiting, email verification or production TLS. Use only synthetic inputs on loopback. Never record raw headers, bodies or secrets.

Design references include [OWASP password storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) and [PyJWT decode options](https://pyjwt.readthedocs.io/en/stable/api.html).
