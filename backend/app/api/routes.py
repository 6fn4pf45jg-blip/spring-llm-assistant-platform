import json
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from sqlalchemy import func

from ..core.config import LORA_OUTPUT_DIR, LORA_TRAINING_DIR
from ..core.errors import public_error
from ..services.evaluation import compare_prompt_outputs
from ..platform_state import get_state
from ..core.schemas import (
    AskRequest,
    LoraExperimentCreate,
    PromptCompareRequest,
    PromptCreate,
    RouterPreviewRequest,
    TicketRequest,
)
from ..infrastructure.store import (
    ClassificationLog,
    LoraExperiment,
    PromptRun,
    PromptTemplate,
    QueryLog,
    SessionLocal,
)

router = APIRouter(prefix="/api")


def _component_status() -> dict:
    qdrant = {"ok": False, "detail": ""}
    state = get_state()
    try:
        state.retriever.qdrant_ready()
        qdrant = {"ok": True, "detail": "connected"}
    except Exception as exc:
        qdrant = {"ok": False, "detail": public_error(exc)}

    llm_available = any(item["available"] for item in state.router.available_models())
    return {
        "qdrant": qdrant,
        "retriever": {
            "ok": True,
            "documents": state.retriever.collection_count(),
        },
        "llm": {
            "ok": llm_available,
            "provider": state.router.active_provider_name,
            "mode": "generation" if llm_available else "retrieval-only",
        },
        "bert": {
            "ok": state.classifier.available,
            "detail": "checkpoint loaded" if state.classifier.available else "checkpoint missing",
        },
        "langfuse": {
            "ok": state.langfuse is not None,
            "detail": "configured" if state.langfuse else "not configured",
        },
    }


@router.get("/health")
def api_health():
    return {"status": "ok", "service": "spring-llm-assistant-platform"}


@router.get("/system")
def system_status():
    return {"components": _component_status()}

@router.get("/search")
def api_search(query: str, top_k: int = 5):
    state = get_state()

    if not 1 <= top_k <= 20:
        raise HTTPException(
            status_code=400,
            detail="top_k должен быть от 1 до 20",
        )

    try:
        results = state.retriever.search(query, top_k=top_k)

        return {
            "query": query,
            "results_count": len(results),
            "results": results,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=public_error(exc),
        )

@router.get("/dashboard")
def dashboard():
    state = get_state()
    session = SessionLocal()
    total = session.query(func.count(QueryLog.id)).scalar() or 0
    success = session.query(func.count(QueryLog.id)).filter(QueryLog.success.is_(True)).scalar() or 0
    avg_latency = session.query(func.avg(QueryLog.latency_ms)).scalar()
    recent = session.query(QueryLog).order_by(QueryLog.id.desc()).limit(8).all()
    series_rows = (
        session.query(func.date(QueryLog.created_at), func.count(QueryLog.id))
        .group_by(func.date(QueryLog.created_at))
        .order_by(func.date(QueryLog.created_at))
        .all()
    )
    session.close()
    active_model = "retrieval-only"
    models = [item for item in state.router.available_models() if item["available"]]
    if models:
        active_model = models[0]["model"]
    return {
        "processed_queries": total,
        "knowledge_documents": len(state.library.list_documents()),
        "indexed_chunks": state.retriever.collection_count(),
        "average_latency_ms": float(avg_latency) if avg_latency is not None else None,
        "success_rate": (success / total) if total else None,
        "active_model": active_model,
        "requests_over_time": [
            {"date": str(day), "count": count} for day, count in series_rows
        ],
        "recent_queries": [
            {
                "id": item.id,
                "created_at": item.created_at.isoformat(),
                "question": item.question,
                "model": item.model,
                "latency_ms": item.latency_ms,
                "success": item.success,
            }
            for item in recent
        ],
        "components": _component_status(),
    }


@router.post("/ask")
def api_ask(request: AskRequest):
    state = get_state()
    started = datetime.now(timezone.utc)
    session = SessionLocal()
    try:
        results = state.retriever.search(request.question, top_k=5)
        answer, decision, retrieval_only = state.router.generate_detailed(
            request.question, results
        )
        latency_ms = (datetime.now(timezone.utc) - started).total_seconds() * 1000
        if state.langfuse:
            try:
                trace = state.langfuse.trace(name="support-rag-query", input=request.question)
                trace.update(
                    output=answer,
                    metadata={"model": decision.model, "retrieval_count": len(results)},
                )
            except Exception:
                pass
        log = QueryLog(
            question=request.question,
            answer=answer,
            model=decision.model,
            provider=decision.provider,
            latency_ms=latency_ms,
            success=True,
            retrieval_count=len(results),
        )
        session.add(log)
        session.commit()
        return {
            "answer": answer,
            "sources": results,
            "selected_model": decision.model,
            "provider": decision.provider,
            "route_reason": decision.reason,
            "query_type": decision.query_type,
            "retrieval_count": len(results),
            "latency_ms": latency_ms,
            "retrieval_only": retrieval_only,
        }
    except Exception as exc:
        latency_ms = (datetime.now(timezone.utc) - started).total_seconds() * 1000
        session.add(
            QueryLog(
                question=request.question,
                answer="",
                model="",
                latency_ms=latency_ms,
                success=False,
                error=public_error(exc),
            )
        )
        session.commit()
        raise HTTPException(status_code=500, detail=public_error(exc))
    finally:
        session.close()


@router.post("/index")
def api_index():
    try:
        return get_state().library.reindex()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=public_error(exc))


@router.get("/documents")
def list_documents():
    return {"items": get_state().library.list_documents()}


@router.get("/documents/{document_id}")
def get_document(document_id: int):
    try:
        return get_state().library.get_document(document_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=public_error(exc))


@router.post("/documents")
async def upload_document(file: UploadFile = File(...)):
    content = await file.read()
    try:
        return get_state().library.save_upload(file.filename or "document.txt", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=public_error(exc))


@router.delete("/documents/{document_id}")
def delete_document(document_id: int):
    library = get_state().library
    try:
        library.delete_document(document_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=public_error(exc))
    library.reindex()
    return {"ok": True}


@router.post("/documents/index")
def index_documents():
    try:
        return get_state().library.reindex()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=public_error(exc))


@router.get("/classifier")
def classifier_status():
    classifier = get_state().classifier
    return {
        "available": classifier.available,
        "message": None if classifier.available else (
            "Обученная модель не найдена. Запустите python scripts/train_bert.py "
            "после подготовки data/tickets.csv."
        ),
    }


@router.post("/classify")
def classify(request: TicketRequest):
    classifier = get_state().classifier
    if not classifier.available:
        raise HTTPException(
            status_code=503,
            detail="Обученная BERT-модель отсутствует. Сначала выполните scripts/train_bert.py.",
        )
    result = classifier.predict_detailed(request.text)
    session = SessionLocal()
    session.add(
        ClassificationLog(
            text=request.text,
            priority=result["priority"],
            confidence=result["confidence"],
            probabilities=json.dumps(result["probabilities"]),
            latency_ms=result["latency_ms"],
        )
    )
    session.commit()
    session.close()
    return result


@router.get("/classify/history")
def classify_history():
    session = SessionLocal()
    rows = session.query(ClassificationLog).order_by(ClassificationLog.id.desc()).limit(20).all()
    session.close()
    return {
        "items": [
            {
                "id": row.id,
                "created_at": row.created_at.isoformat(),
                "text": row.text,
                "priority": row.priority,
                "confidence": row.confidence,
                "probabilities": json.loads(row.probabilities),
                "latency_ms": row.latency_ms,
            }
            for row in rows
        ]
    }


@router.get("/router")
def router_info():
    state = get_state()
    session = SessionLocal()
    rows = session.query(QueryLog.model, func.count(QueryLog.id)).group_by(QueryLog.model).all()
    session.close()
    return {
        "active_provider": state.router.active_provider_name,
        "active_available": state.router.active_provider.is_available(),
        "models": state.router.available_models(),
        "rules": [
            {
                "name": "simple",
                "description": "Короткий вопрос без аналитических маркеров → быстрая модель.",
            },
            {
                "name": "complex",
                "description": "Длина > 350 символов или слова «сравни», «проанализируй», «подробно», «почему», «обоснуй» → более сильная модель.",
            },
        ],
        "usage": [{"model": model or "unknown", "count": count} for model, count in rows],
    }


@router.post("/router/preview")
def router_preview(request: RouterPreviewRequest):
    decision = get_state().router.route(request.question)
    return {
        "query_type": decision.query_type,
        "selected_model": decision.model,
        "provider": decision.provider,
        "reason": decision.reason,
    }


@router.get("/prompts")
def list_prompts():
    session = SessionLocal()
    rows = session.query(PromptTemplate).order_by(PromptTemplate.id.desc()).all()
    session.close()
    return {
        "items": [
            {
                "id": row.id,
                "name": row.name,
                "body": row.body,
                "updated_at": row.updated_at.isoformat(),
            }
            for row in rows
        ]
    }


@router.post("/prompts")
def create_prompt(payload: PromptCreate):
    session = SessionLocal()
    row = PromptTemplate(name=payload.name, body=payload.body)
    session.add(row)
    session.commit()
    session.refresh(row)
    data = {"id": row.id, "name": row.name, "body": row.body}
    session.close()
    return data


@router.put("/prompts/{prompt_id}")
def update_prompt(prompt_id: int, payload: PromptCreate):
    session = SessionLocal()
    row = session.get(PromptTemplate, prompt_id)
    if row is None:
        session.close()
        raise HTTPException(status_code=404, detail="Промпт не найден")
    row.name = payload.name
    row.body = payload.body
    row.updated_at = datetime.now(timezone.utc)
    session.commit()
    session.close()
    return {"ok": True}


@router.post("/prompts/compare")
def compare_prompts(payload: PromptCompareRequest):
    state = get_state()
    results = state.retriever.search(payload.question, top_k=5) if not payload.context else []
    retrieved_ids = [item["document_id"] for item in results]
    context = payload.context or "\n".join(item["text"] for item in results)
    if not state.router.active_provider.is_available():
        raise HTTPException(
            status_code=503,
            detail="Сравнение ответов недоступно: LLM-провайдер не настроен.",
        )
    prompt_a = payload.prompt_a.replace("{context}", context).replace("{question}", payload.question)
    prompt_b = payload.prompt_b.replace("{context}", context).replace("{question}", payload.question)
    if "{context}" not in payload.prompt_a:
        prompt_a = f"{payload.prompt_a}\n\nКонтекст: {context}\nВопрос: {payload.question}"
    if "{context}" not in payload.prompt_b:
        prompt_b = f"{payload.prompt_b}\n\nКонтекст: {context}\nВопрос: {payload.question}"
    answer_a = state.router.complete(prompt_a)
    answer_b = state.router.complete(prompt_b)
    metrics = compare_prompt_outputs(
        answer_a,
        answer_b,
        context,
        payload.gold_answer,
        retrieved_ids,
        payload.relevant_ids,
    )
    session = SessionLocal()
    run = PromptRun(
        question=payload.question,
        context=context,
        gold_answer=payload.gold_answer,
        prompt_a=payload.prompt_a,
        prompt_b=payload.prompt_b,
        answer_a=answer_a,
        answer_b=answer_b,
        metrics_json=json.dumps(metrics),
    )
    session.add(run)
    session.commit()
    run_id = run.id
    session.close()
    return {
        "id": run_id,
        "answer_a": answer_a,
        "answer_b": answer_b,
        "metrics": metrics,
        "retrieved_ids": retrieved_ids,
    }


@router.get("/prompts/runs")
def prompt_runs():
    session = SessionLocal()
    rows = session.query(PromptRun).order_by(PromptRun.id.desc()).limit(20).all()
    session.close()
    return {
        "items": [
            {
                "id": row.id,
                "created_at": row.created_at.isoformat(),
                "question": row.question,
                "metrics": json.loads(row.metrics_json),
            }
            for row in rows
        ]
    }


@router.get("/prompts/runs/{run_id}/export")
def export_prompt_run(run_id: int):
    session = SessionLocal()
    row = session.get(PromptRun, run_id)
    session.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Результат не найден")
    return {
        "id": row.id,
        "created_at": row.created_at.isoformat(),
        "question": row.question,
        "context": row.context,
        "gold_answer": row.gold_answer,
        "prompt_a": row.prompt_a,
        "prompt_b": row.prompt_b,
        "answer_a": row.answer_a,
        "answer_b": row.answer_b,
        "metrics": json.loads(row.metrics_json),
    }


@router.get("/lora")
def lora_overview():
    checkpoints = []
    if LORA_OUTPUT_DIR.exists():
        checkpoints = [str(path.name) for path in LORA_OUTPUT_DIR.iterdir()]
    logs = []
    trainer_state = LORA_TRAINING_DIR / "trainer_state.json"
    if trainer_state.exists():
        logs.append(trainer_state.read_text(encoding="utf-8")[:4000])
    gpu = False
    try:
        import torch

        mps = getattr(torch.backends, "mps", None)
        gpu = torch.cuda.is_available() or (mps is not None and mps.is_available())
    except Exception:
        gpu = False
    session = SessionLocal()
    experiments = session.query(LoraExperiment).order_by(LoraExperiment.id.desc()).all()
    session.close()
    return {
        "gpu_available": gpu,
        "training_note": (
            "Обучение не запускается из веб-интерфейса автоматически. "
            "Сохраните эксперимент и выполните python scripts/train_lora.py."
        ),
        "checkpoints": checkpoints,
        "logs": logs,
        "experiments": [
            {
                "id": item.id,
                "name": item.name,
                "base_model": item.base_model,
                "dataset": item.dataset,
                "epochs": item.epochs,
                "batch_size": item.batch_size,
                "learning_rate": item.learning_rate,
                "status": item.status,
                "note": item.note,
                "created_at": item.created_at.isoformat(),
            }
            for item in experiments
        ],
    }


@router.post("/lora/experiments")
def create_lora_experiment(payload: LoraExperimentCreate):
    gpu = False
    try:
        import torch

        mps = getattr(torch.backends, "mps", None)
        gpu = torch.cuda.is_available() or (mps is not None and mps.is_available())
    except Exception:
        gpu = False
    status = "draft"
    note = "Эксперимент сохранён. Запустите scripts/train_lora.py вручную."
    if not gpu:
        status = "blocked"
        note = "GPU/ускоритель не обнаружен. Тяжёлое обучение из UI не запускается."
    session = SessionLocal()
    row = LoraExperiment(
        name=payload.name,
        base_model=payload.base_model,
        dataset=payload.dataset,
        epochs=payload.epochs,
        batch_size=payload.batch_size,
        learning_rate=payload.learning_rate,
        status=status,
        note=note,
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    data = {"id": row.id, "status": row.status, "note": row.note}
    session.close()
    return data


@router.get("/monitoring")
def monitoring():
    session = SessionLocal()
    total = session.query(func.count(QueryLog.id)).scalar() or 0
    errors = session.query(func.count(QueryLog.id)).filter(QueryLog.success.is_(False)).scalar() or 0
    avg_latency = session.query(func.avg(QueryLog.latency_ms)).scalar()
    usage_rows = session.query(QueryLog.model, func.count(QueryLog.id)).group_by(QueryLog.model).all()
    history = session.query(QueryLog).order_by(QueryLog.id.desc()).limit(30).all()
    session.close()
    return {
        "requests": total,
        "errors": errors,
        "average_latency_ms": float(avg_latency) if avg_latency is not None else None,
        "model_usage": [{"model": model or "unknown", "count": count} for model, count in usage_rows],
        "history": [
            {
                "id": item.id,
                "created_at": item.created_at.isoformat(),
                "question": item.question,
                "model": item.model,
                "provider": item.provider,
                "latency_ms": item.latency_ms,
                "success": item.success,
                "error": item.error,
            }
            for item in history
        ],
        "langfuse_configured": state.langfuse is not None,
        "api_cost": None,
        "api_cost_note": "Стоимость API не запрашивается у провайдера в этом MVP.",
    }
