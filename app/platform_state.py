from .classifier import TicketClassifier
from .knowledge import KnowledgeLibrary
from .llm import LLMRouter
from .retrieval import HybridRetriever
from .store import init_db
from .tracing import get_langfuse


class PlatformState:
    def __init__(self):
        init_db()
        self.retriever = HybridRetriever()
        self.router = LLMRouter()
        self.classifier = TicketClassifier()
        self.langfuse = get_langfuse()
        self.library = KnowledgeLibrary(self.retriever)
        self.library.seed_faq()


_state: PlatformState | None = None


def get_state() -> PlatformState:
    global _state
    if _state is None:
        _state = PlatformState()
    return _state


def set_state(value: PlatformState | None) -> None:
    global _state
    _state = value
