import json
import os
import random
from datetime import datetime

import pandas as pd
from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, url_for
from redis import Redis
from redis.exceptions import RedisError
from rq import Queue

from kreo.shipper import enqueue_log_line

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
LOG_QUEUE = os.getenv("LOG_QUEUE", "health_logs")
LOG_LIST_KEY = os.getenv("LOG_LIST_KEY", "health_recent_logs")
ALERT_LIST_KEY = os.getenv("ALERT_LIST_KEY", "health_recent_alerts")
REDIS_MAX_ITEMS = int(os.getenv("REDIS_MAX_ITEMS", "100"))

app = Flask(__name__)
redis_conn = Redis.from_url(REDIS_URL)
queue = Queue(LOG_QUEUE, connection=redis_conn)


def read_recent_list(key, count=25):
    items = []
    try:
        raw = redis_conn.lrange(key, 0, count - 1)
        for blob in raw:
            try:
                items.append(json.loads(blob))
            except Exception:
                items.append({"message": blob.decode(errors="ignore")})
    except RedisError:
        return []
    return items


def is_redis_available():
    try:
        redis_conn.ping()
        return True
    except RedisError:
        return False


def compute_stats(recent_logs, recent_alerts):
    total_logs = len(recent_logs)
    total_alerts = len(recent_alerts)
    alert_rate = f"{(total_alerts / total_logs * 100):.1f}%" if total_logs else "0.0%"
    last_alert = recent_alerts[0] if recent_alerts else None
    source_counts = {}
    if total_logs:
        df = pd.DataFrame(recent_logs)
        if "source" in df.columns:
            source_counts = df["source"].value_counts().to_dict()
    return {
        "total_logs": total_logs,
        "total_alerts": total_alerts,
        "alert_rate": alert_rate,
        "last_alert": last_alert,
        "model_name": os.getenv("ANOMALY_MODEL", "isolation").title(),
        "threshold": os.getenv("ANOMALY_THRESHOLD", "-0.2"),
        "source_counts": source_counts,
    }


def sample_messages():
    samples = [
        "ERROR Unable to connect to payment gateway",
        "WARN Cache miss for user profile",
        "INFO Background job completed successfully",
        "ERROR Timeout waiting for external API",
        "WARN High memory usage in worker process",
        "ERROR Invalid user session token detected",
        "INFO New deployment triggered by CI/CD pipeline",
    ]
    return [random.choice(samples) for _ in range(4)]


@app.route("/")
def index():
    redis_ok = is_redis_available()
    recent_logs = read_recent_list(LOG_LIST_KEY)
    recent_alerts = read_recent_list(ALERT_LIST_KEY)
    queue_size = 0
    if redis_ok:
        try:
            queue_size = redis_conn.llen(LOG_QUEUE)
        except RedisError:
            queue_size = 0

    stats = compute_stats(recent_logs, recent_alerts)

    return render_template(
        "index.html",
        queue_size=queue_size,
        recent_logs=recent_logs,
        recent_alerts=recent_alerts,
        created_at=datetime.utcnow().isoformat() + "Z",
        redis_ok=redis_ok,
        stats=stats,
        redis_url=REDIS_URL,
        log_queue=LOG_QUEUE,
    )


@app.route("/generate-sample", methods=["POST"])
def generate_sample():
    messages = sample_messages()
    for message in messages:
        enqueue_log_line(message, source="demo")
    return redirect(url_for("index"))


@app.route("/clear-alerts", methods=["POST"])
def clear_alerts():
    if is_redis_available():
        try:
            redis_conn.delete(ALERT_LIST_KEY)
        except RedisError:
            pass
    return redirect(url_for("index"))


@app.route("/alerts")
def alerts_page():
    redis_ok = is_redis_available()
    recent_logs = read_recent_list(LOG_LIST_KEY)
    recent_alerts = read_recent_list(ALERT_LIST_KEY)
    queue_size = 0
    if redis_ok:
        try:
            queue_size = redis_conn.llen(LOG_QUEUE)
        except RedisError:
            queue_size = 0

    stats = compute_stats(recent_logs, recent_alerts)
    return render_template(
        "alerts.html",
        queue_size=queue_size,
        recent_logs=recent_logs,
        recent_alerts=recent_alerts,
        created_at=datetime.utcnow().isoformat() + "Z",
        redis_ok=redis_ok,
        stats=stats,
        redis_url=REDIS_URL,
        log_queue=LOG_QUEUE,
    )


@app.route("/settings")
def settings_page():
    redis_ok = is_redis_available()
    recent_logs = read_recent_list(LOG_LIST_KEY)
    recent_alerts = read_recent_list(ALERT_LIST_KEY)
    queue_size = 0
    if redis_ok:
        try:
            queue_size = redis_conn.llen(LOG_QUEUE)
        except RedisError:
            queue_size = 0

    stats = compute_stats(recent_logs, recent_alerts)
    return render_template(
        "settings.html",
        queue_size=queue_size,
        recent_logs=recent_logs,
        recent_alerts=recent_alerts,
        created_at=datetime.utcnow().isoformat() + "Z",
        redis_ok=redis_ok,
        stats=stats,
        redis_url=REDIS_URL,
        log_queue=LOG_QUEUE,
    )


@app.route("/download-logs")
def download_logs():
    recent_logs = read_recent_list(LOG_LIST_KEY)
    recent_alerts = read_recent_list(ALERT_LIST_KEY)
    payload = {
        "logs": recent_logs,
        "alerts": recent_alerts,
        "exported_at": datetime.utcnow().isoformat() + "Z",
    }
    return jsonify(payload)


@app.route("/send", methods=["POST"])
def send_log():
    message = request.form.get("message", "")
    source = request.form.get("source", "web")
    if not message.strip():
        return redirect(url_for("index"))

    enqueue_log_line(message, source=source)
    return redirect(url_for("index"))


@app.route("/api/log", methods=["POST"])
def api_log():
    payload = request.get_json(silent=True) or {}
    message = payload.get("message") or request.form.get("message")
    source = payload.get("source", "api")
    if not message:
        return jsonify({"ok": False, "error": "Missing message."}), 400

    enqueue_log_line(message, source=source)
    return jsonify({"ok": True, "queued": True})


@app.route("/api/alerts")
def api_alerts():
    return jsonify({"alerts": read_recent_list(ALERT_LIST_KEY)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=os.getenv("FLASK_ENV") == "development")
