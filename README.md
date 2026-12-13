# Spring LLM Assistant Platform

Учебное MVP платформы интеллектуальной поддержки: RAG, классификация срочности, LLM Router, оценка промптов, LoRA-эксперименты и мониторинг. Backend и frontend развиваются как части одного приложения и запускаются совместно.

## Структура проекта

```text
spring-platform/
├── backend/
│   ├── app/
│   │   ├── api/              # HTTP endpoints и маршрутизация
│   │   ├── core/             # конфигурация, ошибки, Pydantic-схемы
│   │   ├── infrastructure/  # SQLite, ORM, tracing
│   │   ├── services/        # RAG, LLM, providers, classifier, evaluation
│   │   ├── main.py           # создание FastAPI-приложения
│   │   └── platform_state.py # сборка зависимостей приложения
│   ├── tests/                # backend-тесты
│   ├── scripts/              # обучение и диагностические скрипты
│   ├── data/                 # FAQ и входные данные
│   ├── storage/              # локальная БД и локальное хранилище Qdrant
│   ├── certs/                # CA bundle
│   ├── docker/               # backend Dockerfile
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── uv.lock
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   └── types/
│   └── docker/               # frontend Dockerfiles и nginx config
├── docker-compose.yml
├── docker-compose.prod.yml
├── .env.example
└── README.md
```

## Архитектура

- `backend/app/api` — HTTP API.
- `backend/app/core` — настройки, схемы и безопасная обработка ошибок.
- `backend/app/services` — бизнес-логика: hybrid retrieval, LLM Router, провайдеры, классификация и оценка.
- `backend/app/infrastructure` — persistence и observability.
- `frontend` — React + TypeScript + Vite + Tailwind.
- Qdrant — векторный индекс (локальный путь или HTTP-сервис).

Поток RAG: hybrid search (E5 + BM25 + RRF) → LLM Router → ответ с источниками. Если LLM-ключи не заданы, работает retrieval-only режим.

## Настройка

```bash
cp .env.example .env
```

Заполните нужные ключи в `.env`. Не коммитьте `.env` и не передавайте его в архиве. Пример безопасных переменных находится в `.env.example`.

## Запуск через Docker Compose

Разработка:

```bash
docker compose up --build
```

- UI: http://localhost:5173
- API: http://localhost:8000
- OpenAPI: http://localhost:8000/docs

Продакшен-сборка:

```bash
docker compose -f docker-compose.prod.yml up --build
```

UI будет доступен на http://localhost.

Перед первым вопросом в Chat откройте «База знаний» и нажмите «Индексировать».

## Локальные тесты backend

Из корня репозитория:

```bash
python -m pip install -r backend/requirements.txt
python -m pip install pytest httpx
python -m pytest
```

Либо установите зависимости через `uv` из `backend`:

```bash
cd backend
uv sync --dev
uv run pytest
```

## Переменные окружения

Основные переменные описаны в `.env.example`: провайдер LLM, ключи API, модели Router, GigaChat, Langfuse, Qdrant и CORS. Ключи не передаются frontend и маскируются в ошибках API. SSL-проверка не отключается.

## Реализовано

- Hybrid RAG, индексация FAQ и загруженных PDF/DOCX/TXT.
- AI Chat с источниками, моделью и latency.
- Dashboard и мониторинг по логам SQLite.
- BERT-классификация при наличии обученного checkpoint.
- LLM Router с абстракцией `LLMProvider` (OpenAI-compatible и GigaChat).
- Сравнение промптов; faithfulness/correctness/hit-rate рассчитываются только при наличии соответствующих данных.
- Карточки LoRA-экспериментов без автоматического запуска обучения.
- Langfuse при наличии настроек.

## Ограничения MVP

- BM25 хранится в памяти процесса.
- Router использует эвристики, а не обученный intent-классификатор.
- Faithfulness — лексическое пересечение, не LLM-as-judge.
- Стоимость API провайдеры в этом MVP не отдают.
- Обучение BERT/LoRA запускается отдельными скриптами, а не из UI.
