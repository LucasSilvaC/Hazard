FROM python:3.14-slim-bookworm
WORKDIR /app
COPY requirements.lock.txt requirements-queue.lock.txt ./
RUN python -m pip install --no-cache-dir -r requirements.lock.txt -r requirements-queue.lock.txt
COPY pyproject.toml ./
COPY hazard_worker/ ./hazard_worker/
COPY hazard_ops/ ./hazard_ops/
COPY hazard_queue/ ./hazard_queue/
RUN python -m pip install --no-cache-dir --no-deps .
USER 65534:65534
CMD ["python", "-u", "-m", "hazard_queue"]
