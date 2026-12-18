import json
import os
import time
from datetime import datetime
from typing import Any, Dict, List

from dotenv import load_dotenv
from redis import Redis
from redis.exceptions import RedisError
from rq import Queue

from .anomaly import AnomalyDetector
from .notifier import Notifier

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
LOG_QUEUE = os.getenv("LOG_QUEUE", "health_logs")
LOG_LIST_KEY = os.getenv("LOG_LIST_KEY", "health_recent_logs")
ALERT_LIST_KEY = os.getenv("ALERT_LIST_KEY", "health_recent_alerts")
REDIS_MAX_ITEMS = int(os.getenv("REDIS_MAX_ITEMS", "100"))

redis_conn = Redis.from_url(REDIS_URL)
queue = Queue(LOG_QUEUE, connection=redis_conn)


def _append_list(key: str, item: Dict[str, Any]):
    try:
        redis_conn.lpush(key, json.dumps(item))
        redis_conn.ltrim(key, 0, REDIS_MAX_ITEMS - 1)
    except RedisError:
        pass


def enqueue_log_line(message: str, source: str = "shipper"):
    payload = {
        "message": message,
        "source": source,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }
    try:
        queue.enqueue(process_log_job, payload)
    except RedisError:
        # If Redis is unavailable, still keep the last log visible in memory.
        _append_list(LOG_LIST_KEY, payload)
    else:
        _append_list(LOG_LIST_KEY, payload)


def process_log_job(payload: Dict[str, Any]):
    message = payload.get("message", "")
    source = payload.get("source", "unknown")
    timestamp = payload.get("timestamp")

    history = [json.loads(item).get("message", "") for item in redis_conn.lrange(LOG_LIST_KEY, 0, 100)]
    detector = AnomalyDetector()
    score = detector.score(message, history)
    alert = detector.inspect(message, score)
    alert.update({"source": source, "timestamp": timestamp or datetime.utcnow().isoformat() + "Z"})

    if detector.is_anomalous(score):
        _append_list(ALERT_LIST_KEY, alert)
        Notifier().notify(alert)
    return alert


def tail_file(path: str, delay: float = 1.0, source: str = "file"):
    with open(path, "r", encoding="utf-8", errors="ignore") as fh:
        fh.seek(0, os.SEEK_END)
        while True:
            line = fh.readline()
            if not line:
                time.sleep(delay)
                continue
            if line.strip():
                enqueue_log_line(line.strip(), source=source)
