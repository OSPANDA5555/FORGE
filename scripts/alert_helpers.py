"""Check the actual loopback Studio asset and Prometheus observations."""
from datetime import datetime, timezone
import json
import time
from urllib.request import build_opener, ProxyHandler

local = build_opener(ProxyHandler({}))

def get(path):
    with local.open("http://127.0.0.1:"+path, timeout=5) as response:
        return response.read()

def wait_for(condition, seconds=160):
    deadline = time.monotonic()+seconds
    while time.monotonic()<deadline:
        try:
            if condition():
                return
        except (ConnectionError, TimeoutError) as exc:
            stamp("transient observation failure", type(exc).__name__)
        time.sleep(1)
    raise RuntimeError("Expected state not observed")

def prometheus(path):
    return json.loads(get("19111/api/v1/"+path))["data"]

def success():
    rows = prometheus("query?query=forge_journey_success")["result"]
    return rows and int(rows[0]["value"][1])

def states():
    return [r["state"] for r in prometheus("alerts")["alerts"]
            if r["labels"]["alertname"]=="GenerationJourneyFailed"]

def stamp(*args):
    print(datetime.now(timezone.utc).isoformat(timespec="milliseconds"),*args,flush=True)

def probe(asset, original, faulty):
    wait_for(lambda: success()==1 and not states() and get("18112/studio.js")==original)
    stamp("baseline journey OK")
    for key in ("journey_success","worker_heartbeat_age_seconds","queue_depth",
                "jobs_failed_total","security_events_total"):
        rows=prometheus("query?query=forge_"+key)["result"]
        if not rows:
            raise RuntimeError("No samples for "+key)
        stamp(key,"series",len(rows))
    try:
        start=time.monotonic()
        asset.write_bytes(faulty)
        stamp("injected incorrect generation URL")
        wait_for(lambda:get("18112/studio.js")==faulty,12)
        stamp("fault served", "localhost:8000/api")
        wait_for(lambda:success()==0)
        stamp("journey failure",round(time.monotonic()-start,3),"seconds since injection")
        wait_for(lambda:"firing" in states())
        elapsed=time.monotonic()-start
        stamp("GenerationJourneyFailed firing",round(elapsed,3),"seconds since injection",
              "liveness",json.loads(get("18112/health"))["status"])
        time.sleep(12)
    finally:
        asset.write_bytes(original)
        stamp("restored asset")
    wait_for(lambda:get("18112/studio.js")==original and success()==1 and not states())
    stamp("recovered, original asset, successful journey and inactive alert")
    time.sleep(15)
    if elapsed >= 300:
        raise RuntimeError("Detection too slow")
