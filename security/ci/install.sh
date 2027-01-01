#!/bin/bash
set -euo pipefail
case "$1" in
  repository)
    path=rhysd/actionlint/releases/download/v1.7.12/actionlint_1.7.12_linux_amd64.tar.gz
    tool=actionlint
    digest=8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8 ;;
  secrets)
    path=gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz
    tool=gitleaks
    digest=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb ;;
  containers)
    path=aquasecurity/trivy/releases/download/v0.77.0/trivy_0.77.0_Linux-64bit.tar.gz
    tool=trivy
    digest=c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6 ;;
  dependencies|static)
    package=pip-audit==2.10.1
    if [[ "$1" == static ]]; then package=bandit==1.9.4; fi
    python3 -m venv "$RUNNER_TEMP/scanner"
    "$RUNNER_TEMP/scanner/bin/pip" install --disable-pip-version-check "$package"
    echo "$RUNNER_TEMP/scanner/bin" >> "$GITHUB_PATH"
    exit ;;
  *) exit 2 ;;
esac
cd "$RUNNER_TEMP"
mkdir -p bin
curl -fsSL --retry 3 "https://github.com/$path" -o scanner.tar.gz
echo "$digest  scanner.tar.gz" | sha256sum -c -
tar -xzf scanner.tar.gz -C bin "$tool"
echo "$RUNNER_TEMP/bin" >> "$GITHUB_PATH"
