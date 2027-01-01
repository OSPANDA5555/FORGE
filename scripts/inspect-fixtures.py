"""Offline request classification without enforcement. Run inside the test image."""
import asyncio
import json
from datetime import UTC, datetime

from starlette.requests import Request
from backend.app.guard import inspect_request


async def exercise():
    for name, path, raw, expected in [
        ("punctuation", "generate", json.dumps({"prompt": "A director's cut: café & rain < 2 cm"}), None),
        ("ordinary prose", "generate", '{"prompt":"A script for a movie about a city"}', None),
        ("literal credential", "auth/login", '{"password":"<script>"}', None),
        ("inert tag", "generate", '{"prompt":"<script></script>"}', "active_markup"),
        ("duplicate property", "generate", '{"prompt":"a","prompt":"b"}', "duplicate_field"),
    ]:
        async def receive():
            return {"type": "http.request", "body": raw.encode()}
        request = Request({"type": "http", "method": "POST", "path": "/api/" + path,
                           "query_string": b"", "headers": [(b"content-type", b"application/json")]}, receive)
        result = await inspect_request(request)
        print(datetime.now(UTC).isoformat(), "observe", name, result or "allow")
        assert result == expected


asyncio.run(exercise())
