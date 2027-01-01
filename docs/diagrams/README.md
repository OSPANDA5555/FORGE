# Architecture maps

Open the editable Mermaid source or the rendered PNG. Solid connections represent the named flow. Dotted connections distinguish monitoring, deployment or administrative paths.

| View | Source | Export |
|---|---|---|
| System and operations | [Mermaid](system.mmd) | [PNG](system.png) |
| Trust boundaries and security | [Mermaid](security.mmd) | [PNG](security.png) |
| Selected findings and retests | [Mermaid](assessment.mmd) | [PNG](assessment.png) |
| Credit and job states | [Mermaid](lifecycle.mmd) | [PNG](lifecycle.png) |

Render each source with Mermaid, for example `mmdc -i docs/diagrams/system.mmd -o docs/diagrams/system.png -s 2` if Mermaid CLI is installed. The assessment references files under evidence/phase-N. See the [register](../security/findings-register.md). The security diagram groups trust zones conceptually. Actual Docker network membership is defined in [Compose](../../compose.yaml). Ownership is enforced for the API role. Worker routines process multiple owners. Reconciliation requires operator review. A worker may claim a pending job before publication confirmation is recorded.
