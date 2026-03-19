FROM python:3.11-slim AS builder

RUN pip install --no-cache-dir poetry==1.8.5

WORKDIR /app

COPY pyproject.toml poetry.lock ./
RUN poetry export -f requirements.txt --without-hashes --without dev -o requirements.txt

# ---

FROM python:3.11-slim

WORKDIR /app

COPY --from=builder /app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080

CMD alembic upgrade head || true; uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}
