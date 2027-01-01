# Release decision

| Signal | Action |
|---|---|
| Any secret match, critical, high, unknown or unclassified finding | Block and review |
| Scanner absent, invalid output, required test fails, suite empty or unexpected skips | Block |
| Missing, failed, skipped or cancelled required job | Block |
| Medium including npm moderate, low or informational | Warn and assign review |
| All required jobs successful | Eligible for human release review |

The final job runs with always() and compares the complete needs result map to the six expected names. A cancellation that prevents the gate itself from executing cannot supply a successful required status. The local all command evaluates fresh process outcomes. Neither path deploys. Existing manual deployment scripts are independent of this decision.

On main require the FORGE DevSecOps gate check from GitHub Actions, preferably the six component jobs too. Require current branches, independent review and code owners for security-sensitive paths. Restrict direct pushes and bypass, including administrator bypass. Confirm actual check names on a first run. No remote settings have been verified.

An exception request needs an exact advisory and affected version or digest, reason, impact and likelihood, compensating controls, responsible owner, review or expiry date and independent security approval. Record it in the findings register. Reassess after any relevant change. No exceptions or bypass switch exist. Any future exception must be narrowly implemented by reviewed change, fail closed after expiry and include tests. Rotate exposed secrets immediately.

The isolated policy tests exercise decision functions with synthetic outcomes. A simulated failure demonstrates the rule only. See the [actual run](../reports/phase-10-report.md) for real scanner results.
