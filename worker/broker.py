import os
from urllib.parse import quote

from celery import Celery

host = os.getenv("REDIS_HOST", "redis")
port = int(os.getenv("REDIS_PORT", "6379"))
password = quote(os.environ["REDIS_PASSWORD"], safe="")
celery = Celery("forge", broker=f"redis://:{password}@{host}:{port}/0")
celery.conf.update(
    task_default_queue="forge",
    accept_content=["json"], task_serializer="json", task_ignore_result=True,
    task_acks_late=True, task_reject_on_worker_lost=True, worker_prefetch_multiplier=1,
    worker_cancel_long_running_tasks_on_connection_loss=True,
    task_soft_time_limit=105, task_time_limit=115,
    broker_connection_retry_on_startup=True, broker_connection_max_retries=None,
    broker_transport_options={"visibility_timeout": 180, "socket_timeout": 4,
                              "socket_connect_timeout": 3, "max_retries": 0},
    task_publish_retry=False, worker_hijack_root_logger=False, worker_redirect_stdouts=False,
)
