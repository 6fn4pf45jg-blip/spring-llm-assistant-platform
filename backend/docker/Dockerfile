FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv

COPY backend/pyproject.toml backend/uv.lock backend/requirements.txt ./
RUN uv sync --frozen --no-dev

COPY backend/app ./app
COPY backend/data ./data
COPY backend/scripts ./scripts
COPY backend/certs ./certs

ENV PATH="/app/.venv/bin:$PATH"
ENV STORAGE_DIR=/app/storage
ENV UPLOAD_DIR=/app/data/uploads
ENV FAQ_PATH=/app/data/faq.json
ENV DATABASE_URL=sqlite:////app/storage/spring.db
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
