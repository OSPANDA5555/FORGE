# GitHub Actions · FORGE DevSecOps

[Public run #1](https://github.com/OSPANDA5555/FORGE/actions/runs/53141123181) passed on [7c59f77](https://github.com/OSPANDA5555/FORGE/commit/7c59f772b85267125bf2cde1c4e25fe00908e676) after a push to main. GitHub displayed 3m 59s. The [job and step results](github-actions.json) include GitHub timestamps and links. The [selected log excerpts](hosted-excerpts.txt) contain the scanner and regression summaries.

All seven jobs completed successfully. Repository validation and Gitleaks passed. The dependency and six-image scans returned no findings within the configured scope. Static analysis reported five medium and two low warnings. The regression job passed 74 pytest tests, 22 unit tests, distributed integration and edge checks. The final gate passed. No policy changes or reruns were needed. The separate load-generator dependencies remain outside the root dependency inventory.

![Signed-out GitHub run summary](github-actions.png)

This is the first full source run. The [workflow history](https://github.com/OSPANDA5555/FORGE/actions/workflows/devsecops.yml) shows subsequent commits, including the publication of this evidence. CI does not deploy a public service.
