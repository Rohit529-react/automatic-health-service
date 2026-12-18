FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY . ./

ENV PYTHONPATH=/app
ENV FLASK_APP=python.py
EXPOSE 5000

CMD ["python", "python.py"]
