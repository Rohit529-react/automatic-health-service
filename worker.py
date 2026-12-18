import os

from dotenv import load_dotenv
from redis import Redis
from rq import Connection, Queue, Worker

from kreo.shipper import process_log_job

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
LOG_QUEUE = os.getenv("LOG_QUEUE", "health_logs")

redis_conn = Redis.from_url(REDIS_URL)
queue = Queue(LOG_QUEUE, connection=redis_conn)


if __name__ == "__main__":
    print("[worker] starting worker for queue: %s" % LOG_QUEUE)
    with Connection(redis_conn):
        worker = Worker([queue], name="health-monitor-worker")
        worker.work()
