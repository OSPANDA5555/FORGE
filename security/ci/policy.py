"""Pure decision logic shared by the local runner and policy tests."""
REQUIRED = ("repository", "secrets", "dependencies", "static", "regression", "containers")


def disposition(severity):
    return "warning" if severity.upper() in {"LOW", "MEDIUM", "MODERATE", "INFO"} else "block"


def eligible(outcomes):
    return set(outcomes) == set(REQUIRED) and all(outcomes[job] == "success" for job in REQUIRED)
