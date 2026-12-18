# Automatic Health Service

A Python-based microservice health and log monitor with local queueing, anomaly detection, and notification support.

## Features

- Centralized log ingestion and buffering with Redis/RQ
- Unsupervised anomaly detection using IsolationForest or K-Means
- Notification engine for Discord, Slack, and SMTP email
- Web dashboard to inspect alerts and submit logs
- Local `kreo` package for reusable monitoring utilities

## Getting Started

1. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and configure your webhook / SMTP settings.

3. Start Redis locally:
   ```bash
   docker compose up -d redis
   ```

4. Run the web app:
   ```bash
   python python.py
   ```

5. In another terminal, start the worker:
   ```bash
   python worker.py
   ```

## Docker

Build and run the full stack with Docker Compose:

```bash
docker compose up --build
```

Then open `http://localhost:5000`.

## Development

- `python.py` contains the Flask web dashboard and ingestion API.
- `worker.py` processes log lines stored in Redis and triggers anomaly detection.
- `log_shipper.py` reads an application log file and sends each new line into the queue.
- `kreo/` is a local package with anomaly, notifier, and shipping utilities.
- Use `/alerts` for alert review and `/settings` to inspect runtime configuration.
