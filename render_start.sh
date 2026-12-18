#!/bin/sh
set -eu
python worker.py &
exec gunicorn --bind "0.0.0.0:${PORT:-10000}" --workers 1 python:app
