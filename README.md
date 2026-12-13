# Spring LLM Assistant Platform

Учебное MVP платформы интеллектуальной поддержки: RAG, классификация срочности, LLM Router, оценка промптов, LoRA-эксперименты и мониторинг. Это одно приложение с общим backend и веб-интерфейсом, а не набор независимых сервисов.

## Архитектура

- `app/` — FastAPI, retrieval, LLM-провайдеры, классификатор, SQLite-хранилище метрик.
- `frontend/` — React + TypeScript + Vite + Tailwind.
- `scripts/` — обучение BERT и LoRA, не запускается при старте API.
- `docker/` — Dockerfile backend и frontend.
- Qdrant — векторный индекс (локальный путь или HTTP-сервис).

Поток RAG: hybrid search (E5 + BM25 + RRF) → LLM Router → ответ с источниками. Если LLM-ключи не заданы, работает retrieval-only режим.

## Установка

Зависимости Python фиксируются через `uv.lock`. Локальный `.venv` создавать не нужно, если используете Docker Compose.

```bash
cp .env.example .env
# заполните LLM_API_KEY или GIGACHAT_CREDENTIALS при необходимости
```

## Запуск через Docker Compose (рекомендуется)

Разработка с примонтированным кодом:

```bash
docker compose up --build
```

- UI: http://localhost:5173
- API: http://localhost:8000
- OpenAPI: http://localhost:8000/docs

Прод:

```bash
docker compose -f docker-compose.prod.yml up --build
```

Интерфейс будет на http://localhost.

Перед первым вопросом в Chat откройте «База знаний» и нажмите «Индексировать».

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `LLM_PROVIDER` | `openai` или `gigachat` |
| `LLM_API_KEY` | ключ OpenAI-compatible API |
| `LLM_BASE_URL` | base URL провайдера |
| `LLM_CHEAP_MODEL` / `LLM_EXPENSIVE_MODEL` | модели роутера |
| `GIGACHAT_CREDENTIALS` | ключ GigaChat |
| `GIGACHAT_CA_BUNDLE` | путь к российскому корневому сертификату |
| `LANGFUSE_*` | опциональная трассировка |
| `QDRANT_URL` | HTTP Qdrant, в Docker задаётся автоматически |
| `QDRANT_PATH` | локальный диск, если URL пуст |
| `CORS_ORIGINS` | разрешённые origin frontend |

Ключи не отдаются frontend и маскируются в ошибках API. SSL не отключается. Для GigaChat положите CA bundle в `certs/russian_trusted_root_ca_pem.crt`.
