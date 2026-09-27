FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN python -m pip install --no-cache-dir --disable-pip-version-check -r /app/requirements.txt
COPY pipeline /app/pipeline
COPY config /app/config

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

VOLUME ["/app/data", "/app/output"]
CMD ["python", "-m", "pipeline.main", "scheduler"]
