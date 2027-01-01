"""Infrastructure regression checks in the isolated application image."""
from pathlib import Path
import re

import pytest
from sqlalchemy.exc import OperationalError

from backend.tests.test_app import anyio_backend, client
from backend.app import main


@pytest.mark.anyio
async def test_readiness_separate_from_liveness(client, monkeypatch):
    assert (await client.get("/ready")).json() == {"status": "ready"}

    def offline():
        raise OperationalError("synthetic", None, Exception())

    monkeypatch.setattr(main, "transaction", offline)
    response = await client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
    assert (await client.get("/health")).status_code == 200


def test_same_origin_assets():
    assets = "".join(file.read_text() for file in Path("frontend").glob("*") if file.is_file())
    assert not re.search(r"(localhost|127\.0\.0\.1|\[::1\])(:\d+)?/api", assets, re.I)
    assert 'fetch("/api/"' in assets
