# FORGE local assessment scope

Phase 6 covers the developer's FORGE source, its Docker Compose deployment and isolated test projects created by the repository scripts. Use only generated identities under example.com, fictional prompts and mock references. The purpose is to verify documented security contracts and remediate confirmed defects.

| Included | Allowed activity |
|---|---|
| Studio and Nginx on IPv4 loopback | Review delivered assets, inspect normal browser requests, check configured headers and routes |
| Authentication, account, job and credit API | Exercise the application in the local test container with deterministic assertions and synthetic owners |
| PostgreSQL, Redis, dispatcher, worker | Review application access patterns, run existing role checks and synthetic transaction regressions in disposable projects |
| Local monitoring | Verify restricted access, health, dashboard queries and absence of configured credentials in sampled output |

Do not test EDXSO, production services, third parties, real customers or unrelated local services. No destructive tests on user data, credential stuffing, guessing, external data extraction, broad discovery, denial of service or automated exploitation. The existing distributed availability regression stops only the services it provisions. It never uses the demo volume. The browser check uses a new account and does not submit credentials through a disabled client. No secret-bearing HAR, authentication header, password, raw environment dump or unredacted log should be retained.

Review individual checks on a trusted machine. Stop on a failed previous acceptance gate or unexpected environment. Verify bindings before using a browser. Keep monitoring endpoints private. Full PostgreSQL grants and RLS assessment is deferred to Phase 7, pending explicit authorization. This review provides no production certification.
