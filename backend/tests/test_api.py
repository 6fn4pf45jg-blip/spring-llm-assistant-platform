from fastapi.testclient import TestClient

from app.main import app
from app.platform_state import PlatformState, set_state


class DummyRetriever:
    def search(self, question, top_k=5):
        return [
            {
                "document_id": "faq-1",
                "source": "refund_policy.txt",
                "text": "Возврат можно запросить в течение 14 дней.",
                "rrf_score": 0.03,
            }
        ]

    def collection_count(self):
        return 5

    def qdrant_ready(self):
        return True

    def index_documents(self, documents):
        return len(documents)


class DummyLibrary:
    def reindex(self):
        return {"indexed_chunks": 5, "documents": 2}

    def list_documents(self):
        return [
            {
                "id": 1,
                "name": "refund_policy.txt",
                "format": "txt",
                "uploaded_at": "2026-01-01T00:00:00",
                "status": "indexed",
                "chunk_count": 1,
                "source_kind": "faq",
            }
        ]


class DummyRouter:
    active_provider_name = "openai"

    class _Provider:
        def is_available(self):
            return False

    active_provider = _Provider()

    def available_models(self):
        return [{"provider": "openai", "model": "dummy", "available": False}]

    def generate_detailed(self, question, results):
        from app.services.llm import RouteDecision

        return (
            "LLM API не настроен. Найденный контекст:\n" + results[0]["text"],
            RouteDecision("retrieval-only", "none", "simple", "no provider"),
            True,
        )

    def route(self, question):
        from app.services.llm import RouteDecision

        return RouteDecision("retrieval-only", "none", "simple", "no provider")


class DummyClassifier:
    available = False


def build_dummy_state():
    state = PlatformState.__new__(PlatformState)
    state.retriever = DummyRetriever()
    state.library = DummyLibrary()
    state.router = DummyRouter()
    state.classifier = DummyClassifier()
    state.langfuse = None
    return state


def test_health():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ask_retrieval_only(monkeypatch):
    from app import store

    store.init_db()
    set_state(build_dummy_state())
    client = TestClient(app)
    response = client.post("/ask", json={"question": "Когда можно запросить возврат?"})
    assert response.status_code == 200
    body = response.json()
    assert body["selected_model"] == "retrieval-only"
    assert body["retrieval_only"] is True
    assert "14 дней" in body["answer"]
    assert "api_key" not in str(body).lower()


def test_classifier_missing_model():
    set_state(build_dummy_state())
    client = TestClient(app)
    response = client.get("/api/classifier")
    assert response.status_code == 200
    assert response.json()["available"] is False
