FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml ./
COPY ./app ./app
COPY alembic.ini ./
COPY migrations ./migrations

COPY videos.json ./

RUN uv pip install --system --no-cache .

CMD ["sh", "-c", "alembic upgrade head && start"]
