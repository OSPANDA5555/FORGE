"""Verify the documented HTTP contract against our own running Compose proxy."""
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import json
from common import base_url
from smoke import check

base = base_url()
print(datetime.now(timezone.utc).isoformat(), "FORGE proxy checks")


def verify(path, status, method="GET", body=None, media="application/json"):
    headers = {"Origin": "http://example.invalid", "Content-Type": media}
    if method == "OPTIONS":
        headers["Access-Control-Request-Method"] = "POST"
    try:
        result = urlopen(Request(base + path, data=body, method=method, headers=headers), timeout=7)
    except HTTPError as exc:
        result = exc
    check(result.status == status, f"Unexpected {result.status} on {path}")
    h = result.headers
    check(h["X-Content-Type-Options"] == "nosniff" and h["Referrer-Policy"] == "no-referrer"
          and h["X-Frame-Options"] == "DENY" and h["Cache-Control"] == "no-store", "Header policy")
    check(not h.get("Set-Cookie") and not h.get("Access-Control-Allow-Origin"), "Unexpected browser grant")
    policy = h["Content-Security-Policy"] or ""
    for directive in ("frame-ancestors 'none'", "default-src 'none'", "form-action 'none'",
                      "script-src 'self'", "connect-src 'self'", "base-uri 'none'"):
        check(directive in policy, "CSP mismatch")
    if status >= 400:
        data = json.load(result)
        check(set(data) == {"error"} and set(data["error"]) == {"status", "message"}
              and data["error"]["status"] == status, "Unexpected error envelope")
    print(method, path, status, "PASS")


verify("/studio", 200)
verify("/health", 200)
verify("/api/auth/me", 401)
verify("/api/auth/login", 405, "OPTIONS")
verify("/api/auth/login", 415, "POST", b"synthetic", "text/plain")
verify("/api/auth/login", 413, "POST", b"x" * 33000)
for route in ("/metrics", "/ready", "/docs", "/redoc", "/openapi.json"):
    verify(route, 404)
print("PASS CSP, framing, MIME, referrer, no-store, no cookies or cross-origin grant, JSON errors")
