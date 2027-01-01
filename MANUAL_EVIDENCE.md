# Independent verification checklist

Publication and [hosted execution](evidence/cicd/hosted.md) are complete. No additional screenshot is required for that run.

1. Open [FORGE](https://github.com/OSPANDA5555/FORGE) and [Actions](https://github.com/OSPANDA5555/FORGE/actions) in a signed-out browser. Compare the recorded commit and seven job outcomes with the linked run.
2. Review the [submission guide](SUBMISSION.md), full-resolution evidence, static analysis warnings and fictional incident PDF.
3. On a fresh clone use `sh scripts/setup.sh`. On an existing deployment use `sh scripts/status.sh`. Run `python3 scripts/infra-check.py` and `python3 scripts/monitoring-check.py`.
4. Verify one synthetic job in [Studio](http://127.0.0.1:8000/studio) and check the balance and [Grafana](http://127.0.0.1:3000/d/forge-ops/forge-operational-overview).
5. Record only verification you personally performed. Keep local configuration, credentials and backups private.
