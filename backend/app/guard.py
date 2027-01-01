"""Small, application-specific request firewall and generation admission rules."""
import asyncio
import json
import os
import re
from functools import cache

from fastapi import HTTPException, Request
from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

from . import metrics

ACTIVE_LIMIT = int(os.getenv("ACTIVE_JOB_LIMIT", "5"))
if not 1 <= ACTIVE_LIMIT <= 10:
    raise RuntimeError("ACTIVE_JOB_LIMIT must be between 1 and 10")

# Inspect decoded fields, not a raw JSON string. Credentials remain opaque.
MARKUP = re.compile(r"<\s*(?:script|iframe|object|embed)\b|<[^<>]{1,256}\bon[a-z]{2,32}\s*=", re.I)
WRITES = {"/api/generate", "/api/auth/register", "/api/auth/login"}


class DuplicateField(ValueError):
    pass


def unique_fields(pairs):
    fields = {}
    for name, value in pairs:
        if name in fields:
            raise DuplicateField
        fields[name] = value
    return fields


async def inspect_request(request: Request):
    path = request.url.path.rstrip("/")
    if not path.startswith("/api/"):
        return None
    if request.headers.get("content-encoding", "identity").lower() != "identity":
        return "encoded_body"
    if any(MARKUP.search(v) for pair in request.query_params.multi_items() for v in pair):
        return "active_markup"
    if request.method != "POST" or path not in WRITES:
        return None
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        return None
    try:
        fields = json.loads(await request.body(), object_pairs_hook=unique_fields)
    except DuplicateField:
        return "duplicate_field"
    except (ValueError, RecursionError):
        return None  # FastAPI owns malformed input responses.
    if isinstance(fields, dict):
        for key in ("email", "prompt"):
            if isinstance(fields.get(key), str) and MARKUP.search(fields[key]):
                return "active_markup"
    return None


class EdgeEvents(asyncio.DatagramProtocol):
    """Count the proxy's fixed event marker only. Never persist datagram contents."""
    def datagram_received(self, data, addr):
        if data.rstrip().endswith(b"forge_limit: rejected"):
            metrics.security.labels("edge_rate").inc()


# One key per verified user. Rejections do not prolong the window.
WINDOW = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return {count, redis.call('TTL', KEYS[1])}
"""


@cache
def store():
    return Redis(host="limits", password=os.environ["LIMIT_PASSWORD"],
                 socket_connect_timeout=1, socket_timeout=1, retry=Retry(NoBackoff(), 0))


def admit(request, owner):
    try:
        count, ttl = store().eval(WINDOW, 1, f"generate:{owner}", 30)
        if ttl < 0:
            raise RedisError
    except RedisError:
        request.state.security = "limit_unavailable"
        raise HTTPException(503, headers={"Retry-After": "5"}) from None
    if count > 12:
        request.state.security = "user_rate"
        raise HTTPException(429, headers={"Retry-After": str(max(1, ttl))})

