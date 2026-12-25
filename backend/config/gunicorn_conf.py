"""Production web server: `gunicorn -c python:config.gunicorn_conf config.wsgi`."""

import os
import tempfile
from typing import Any

from shared_kernel.infrastructure.observability import json_logging_config

# Each process writes its metrics here. A new folder on each start, set before anything imports
# prometheus_client, because that library reads it once.
os.environ["PROMETHEUS_MULTIPROC_DIR"] = tempfile.mkdtemp(prefix="metrics-")

bind = "0.0.0.0:8000"
# Threads of one process take turns, so more processes help far more than more threads:
# deploy/speed_test.py measured 3 times as many orders with 4 x 2 as with 2 x 4
workers = int(os.getenv("WEB_CONCURRENCY", "4"))
threads = int(os.getenv("WEB_THREADS", "2"))
timeout = 30
# Replaces each process now and then, so a slow memory leak can't build up
max_requests = 2000
max_requests_jitter = 200
worker_tmp_dir = "/dev/shm"
control_socket_disable = True
logconfig_dict = json_logging_config()
# The request middleware writes a better access line
logconfig_dict["loggers"]["gunicorn.access"] = {"handlers": [], "propagate": False}


def child_exit(server: Any, worker: Any) -> None:
    from prometheus_client.multiprocess import mark_process_dead

    mark_process_dead(worker.pid)
