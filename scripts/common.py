"""Local Compose control helpers. Never print the rendered configuration."""
import json
import os
import subprocess

from setup import validate
from smoke import check


def run(*args, **kwargs):
    return subprocess.check_output(args, text=True, **kwargs).strip()


def dc(*args):
    return run("docker", "compose", *args)


def config():
    result = json.loads(dc("config", "--format", "json"))
    services = result["services"]
    env = {}
    for name in ("db", "app", "worker", "dispatcher", "redis", "grafana", "journey"):
        env.update(services[name]["environment"])
    validate(env)
    check(30 <= int(env["SIMULATION_MIN"]) <= int(env["SIMULATION_MAX"]) <= 90,
          "invalid demonstration delay")
    check(env["REDIS_HOST"] == "redis" and env["REDIS_PORT"] == "6379", "use the private broker")
    check(env["FORGE_LOG_LEVEL"] in ("INFO", "WARNING", "ERROR"), "invalid log level")
    check(env["FORGE_DB"] in ("forge", "forge_test"), "unexpected database")
    command = services["worker"]["command"]
    check(any(c in [f"--concurrency={i}" for i in range(1, 5)] for c in command),
          "use 1 through 4 workers")
    return result


def dbname():
    return config()["services"]["db"]["environment"]["POSTGRES_DB"]


def sql(statement, database=None):
    return dc("exec", "-T", "db", "psql", "-U", "postgres", "-d", database or dbname(),
              "-v", "ON_ERROR_STOP=1", "-At", "-c", statement)


def base_url():
    address = dc("port", "proxy", "8080")
    check(address.startswith("127.0.0.1:"), "entry point must be IPv4 loopback")
    return "http://" + address


def ready():
    dc("exec", "-T", "app", "python", "-c",
       "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/ready', timeout=6)")
    print("PASS internal readiness via application SQL role")
