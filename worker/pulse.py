"""One freshness timestamp per service, regardless of replica count."""
import time

from redis import Redis, RedisError

from redis.backoff import NoBackoff
from redis.retry import Retry

from .broker import celery

store = Redis.from_url(celery.conf.broker_url, socket_timeout=0.4, socket_connect_timeout=0.4,
                       retry=Retry(NoBackoff(), 0))


def pulse(service):
    try:
        store.set("pulse:" + service, time.time(), ex=120)
    except RedisError:
        # Monitoring must not interrupt task delivery.
        pass
