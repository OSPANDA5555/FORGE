# Security incident response

1. **Detect.** The on-call engineer records UTC time, release identifier, affected component and scanner or alert signal. Check telemetry health.
2. **Triage.** The security lead assigns urgency based on confirmed exposure, affected users, duration and potential harm. Keep suspected and confirmed impact separate.
3. **Contain.** Pause promotion, isolate affected services and apply the scenario actions below. Maintain a record of decisions.
4. **Preserve evidence.** Keep original logs and reports in access-controlled storage with timestamps, checksums and access records. Share only redacted counts, advisory IDs and approved extracts. Exclude tokens, credentials, request bodies and user records from tickets and Git.
5. **Remediate.** The component owner corrects the cause and adds or runs a regression test.
6. **Recover.** The release engineer verifies a known-good build, passes the gate, checks health, jobs, credit invariants and monitoring, then restores traffic gradually. Watch for recurrence.
7. **Communicate.** The incident lead updates affected engineering teams during response. Escalate suspected data disclosure promptly to the privacy lead for notification decisions. Record scope, uncertainty and next update time.
8. **Review.** Document timeline, impact, detection gaps, changes, owners, deadlines and retest evidence.

## Credentials

Stop promotion. Revoke the affected key at its issuer immediately. Rotate dependent passwords and signing keys, invalidate affected sessions, replace server-side values and restart consumers. Verify old access is disabled. Review usage since earliest possible exposure. Coordinate any history cleanup after containment and rescan all refs. Deleting a file alone cannot revoke credentials.

## Dependencies and images

For a critical dependency, identify each installed version, runtime reachability and affected builds. Disable the affected feature if needed. Select a supported patched pin and rerun dependency and regression checks. For a vulnerable image, quarantine the digest and identify running copies. Rebuild from a reviewed base or remove the unnecessary component. Rescan the replacement ID. Roll back only to a verified compatible image and schema.

## Access

For RepeatedAuthorizationFailures, compare 403 and concealed 404 counts with deployment changes, stale links and approved tests. Correlate sanitized request IDs and check ownership and RLS tests. Restrict affected routes if abuse persists. For confirmed unauthorized data access, immediately disable the affected path, revoke compromised sessions, preserve access records and scope exposed objects. Retest tenant boundaries before restoration.

## Volume

For AbnormalAPIRequestVolume, compare edge and account rejections, client retries, quota availability, latency and queue depth. Pause accidental test traffic, correct retry loops or apply temporary scoped limits. Check legitimate access and remove temporary controls after sustained recovery.

## Local verification commands

From the repository root, record release and service health privately. Never print expanded environment settings in evidence.

```sh
sh scripts/status.sh
python3 scripts/infra-check.py
python3 scripts/monitoring-check.py
python3 scripts/release.py rollback-check
```

The last command requires a previous verified version and can restore missing local image tags. On a first deployment there is no earlier release. Follow [rollback](rollback.md) only after reviewing compatibility and vulnerability status. After containment run `sh scripts/security-check.sh regression` and repeat the affected gate using the [pipeline instructions](../security/devsecops-pipeline.md).
