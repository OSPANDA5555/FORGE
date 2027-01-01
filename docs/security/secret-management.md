# Secret handling

Keep local configuration in ignored .env files. The example leaves credentials blank. Never put credentials into browser code, image layers, build arguments or workflow variables. Generate independent synthetic secrets inside each test project. Docker uses a deny-by-default build context. Git excludes local credentials, backups, dependency trees and scanner output. Ignore files cannot untrack earlier commits.

Gitleaks 8.30.1 scans a private temporary copy of Git candidates including untracked, non-ignored files. A full checkout additionally scans all available refs via git log --all. Shallow clones fail. No history exists before a first commit. CI requires history. Redaction is enabled, inline allow comments are ignored, and any match blocks. Inspect restricted local metadata for paths and rule IDs. Never upload raw reports. No custom broad exceptions were added.

Detection is heuristic. Generic passwords, binary content, ignored local files, unavailable refs and secrets outside Git can escape detection. Review the staged diff, Docker context and example settings manually. Keep the repository private. Follow [credential response](../runbooks/security-incident-response.md#credentials) for any genuine exposure.
