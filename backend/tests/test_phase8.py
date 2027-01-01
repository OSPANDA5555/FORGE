import asyncio
import json

import pytest
from redis import RedisError

from backend.app import guard, metrics, main
from backend.tests.test_phase2 import anyio_backend, client, isolated, pair, snapshot

pytestmark = pytest.mark.anyio


async def generate(client, headers, key, prompt="Fictional daylight"):
    return await client.post("/api/generate", headers={**headers, "Idempotency-Key": str(key)},
                             json={"prompt": prompt})


async def test_firewall(client, pair, monkeypatch):
    (actor, headers), _ = pair
    logs = []
    monkeypatch.setattr(main.logger, "log", lambda level, line: logs.append(json.loads(line)))
    for body, reason in [('{"prompt":"<script></script>"}', "active_markup"),
                         ('{"prompt":"a","prompt":"b"}', "duplicate_field")]:
        response = await client.post("/api/generate", content=body,
            headers={**headers, "Idempotency-Key": "fire", "Content-Type": "application/json"})
        assert response.status_code == 403
        assert logs[-1]["rule"] == reason and logs[-1]["security"] == "waf_block"
        assert body not in str(logs) and headers["Authorization"] not in str(logs)
    assert snapshot(actor) == (100, 0, 100, 1)
    assert (await generate(client, headers, 0, "Director's cut: café & rain < 2 cm")).status_code == 202


async def test_quota_concurrency(client, pair):
    (actor, headers), _ = pair
    results = await asyncio.gather(*(generate(client, headers, i) for i in range(8)))
    assert sorted(r.status_code for r in results) == [202]*5 + [429]*3
    key = next(i for i, r in enumerate(results) if r.status_code == 202)
    assert (await generate(client, headers, key)).status_code == 202
    assert snapshot(actor) == (100, 50, 50, 6)
    print("8 contenders, 5 committed, 3 quota rejections, replay accepted, 50 held")


async def test_atomic_window(client, pair):
    (actor, headers), (_, other) = pair
    responses = await asyncio.gather(*(generate(client, headers, "same") for _ in range(16)))
    assert sorted(r.status_code for r in responses) == [202]*12 + [429]*4
    assert all(1 <= int(r.headers["retry-after"]) <= 30 for r in responses if r.status_code == 429)
    assert snapshot(actor) == (100, 10, 90, 2)
    assert (await generate(client, other, "same")).status_code == 202
    assert 0 <= guard.store().ttl(f"generate:{actor}") <= 30
    print("16 concurrent attempts, 12 admitted, 4 limited, 1 hold. Second user admitted.")


async def test_unavailable(client, pair, monkeypatch):
    (actor, headers), _ = pair
    def fail(*args):
        raise RedisError
    monkeypatch.setattr(guard.store(), "eval", fail)
    before = metrics.registry.get_sample_value("forge_security_events_total", {"reason": "limit_unavailable"})
    assert (await generate(client, headers, 1)).status_code == 503
    assert snapshot(actor) == (100, 0, 100, 1)
    assert metrics.registry.get_sample_value("forge_security_events_total", {"reason": "limit_unavailable"}) == before + 1


def test_limiter_acl(isolated):
    from redis.exceptions import NoPermissionError
    with pytest.raises(NoPermissionError):
        guard.store().incr("unrelated")
    with pytest.raises(NoPermissionError):
        guard.store().get("generate:private")
