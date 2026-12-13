import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router as api_router
from .core.config import CORS_ORIGINS
from .core.errors import public_error
from .platform_state import get_state
from .core.schemas import AskRequest, AskResponse, PromptTestRequest, Source, TicketRequest, TicketResponse
from .infrastructure.store import QueryLog, SessionLocal, init_db

app = FastAPI(title="Spring LLM Assistant Platform", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok", "service": "spring-llm-assistant-platform"}


@app.post("/index")
def index_documents():
    try:
        result = get_state().library.reindex()
        return {
            "indexed_documents": result["indexed_chunks"],
            "collection": "spring_support_docs",
            **result,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=public_error(exc))


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    state = get_state()
    started = time.perf_counter()
    session = SessionLocal()
    try:
        results = state.retriever.search(request.question, top_k=5)
        answer, decision, retrieval_only = state.router.generate_detailed(
            request.question, results
        )
        sources = [
            Source(
                document_id=item["document_id"],
                source=item["source"],
                text=item["text"],
                score=item.get("rrf_score"),
            )
            for item in results
        ]
        if state.langfuse:
            try:
                trace = state.langfuse.trace(name="support-rag-query", input=request.question)
                trace.update(output=answer, metadata={
                    "model": decision.model, "retrieval_count": len(results)
                })
            except Exception:
                pass
        latency_ms = (time.perf_counter() - started) * 1000
        session.add(
            QueryLog(
                question=request.question,
                answer=answer,
                model=decision.model,
                provider=decision.provider,
                latency_ms=latency_ms,
                success=True,
                retrieval_count=len(results),
            )
        )
        session.commit()
        return AskResponse(
            answer=answer,
            sources=sources,
            selected_model=decision.model,
            retrieval_count=len(results),
            latency_ms=latency_ms,
            provider=decision.provider,
            route_reason=decision.reason,
            query_type=decision.query_type,
            retrieval_only=retrieval_only,
        )
    except Exception as exc:
        session.add(
            QueryLog(
                question=request.question,
                success=False,
                error=public_error(exc),
                latency_ms=(time.perf_counter() - started) * 1000,
            )
        )
        session.commit()
        raise HTTPException(status_code=500, detail=public_error(exc))
    finally:
        session.close()


@app.post("/classify-ticket", response_model=TicketResponse)
def classify_ticket(request: TicketRequest):
    try:
        result = get_state().classifier.predict_detailed(request.text)
        return TicketResponse(
            priority=result["priority"],
            confidence=result["confidence"],
            note="Prediction from fine-tuned BERT checkpoint",
            probabilities=result["probabilities"],
            latency_ms=result["latency_ms"],
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=public_error(exc))


@app.post("/prompt-evaluation")
def prompt_evaluation(request: PromptTestRequest):
    context, question = request.context, request.question
    prompt_v1 = f"Ответь на вопрос по контексту. Контекст: {context}. Вопрос: {question}"
    prompt_v2 = (
        "Используй только факты из контекста. Если данных недостаточно, скажи об этом. "
        f"Контекст: {context}. Вопрос: {question}"
    )
    return {
        "prompt_v1": prompt_v1,
        "prompt_v2": prompt_v2,
        "evaluation_note": (
            "Запусти обе версии на одинаковом тестовом наборе; "
            "оцени корректность, опору на контекст и соблюдение формата."
        ),
    }
