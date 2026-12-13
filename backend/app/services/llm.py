from dataclasses import dataclass

from ..core.config import LLM_CHEAP_MODEL, LLM_EXPENSIVE_MODEL
from .providers import LLMProvider, build_providers, default_provider_name


@dataclass
class RouteDecision:
    model: str
    provider: str
    query_type: str
    reason: str


class LLMRouter:
    """Rule-based routing across configured LLM providers."""

    def __init__(self):
        self.providers = build_providers()
        self.active_provider_name = default_provider_name(self.providers)

    @property
    def active_provider(self) -> LLMProvider:
        return self.providers[self.active_provider_name]

    def available_models(self) -> list[dict]:
        items = []
        for name, provider in self.providers.items():
            for model in provider.list_models():
                items.append({
                    "provider": name,
                    "model": model,
                    "available": provider.is_available(),
                })
        return items

    def choose_model(self, question: str) -> str:
        return self.route(question).model

    def route(self, question: str) -> RouteDecision:
        provider_name = self.active_provider_name
        provider = self.active_provider
        models = provider.list_models()
        cheap = models[0]
        expensive = models[-1] if len(models) > 1 else cheap
        if provider_name == "openai":
            cheap = LLM_CHEAP_MODEL
            expensive = LLM_EXPENSIVE_MODEL
        complex_markers = ("сравни", "проанализируй", "подробно", "почему", "обоснуй")
        lowered = question.lower()
        if len(question) > 350 or any(word in lowered for word in complex_markers):
            return RouteDecision(
                model=expensive,
                provider=provider_name,
                query_type="complex",
                reason="Длинный запрос или маркеры аналитического вопроса — выбрана более сильная модель.",
            )
        return RouteDecision(
            model=cheap,
            provider=provider_name,
            query_type="simple",
            reason="Короткий фактический вопрос — выбрана быстрая модель.",
        )

    def generate(self, question: str, context_docs: list[dict]) -> tuple[str, str]:
        answer, decision, _ = self.generate_detailed(question, context_docs)
        return answer, decision.model

    def generate_detailed(
        self, question: str, context_docs: list[dict], prompt: str | None = None
    ) -> tuple[str, RouteDecision, bool]:
        decision = self.route(question)
        provider = self.providers.get(decision.provider)
        if provider is None or not provider.is_available():
            context = "\n".join(doc["text"] for doc in context_docs)
            answer = "LLM API не настроен. Найденный контекст:\n" + context
            return answer, RouteDecision(
                model="retrieval-only",
                provider="none",
                query_type=decision.query_type,
                reason="Провайдер недоступен, возвращён только найденный контекст.",
            ), True

        context = "\n\n".join(
            f"Источник: {doc['source']}\nФрагмент: {doc['text']}"
            for doc in context_docs
        )
        system_prompt = prompt or (
            "Ты ассистент службы поддержки. Отвечай на русском языке. "
            "Используй только предоставленный контекст. Если ответа нет, "
            "сообщи, что информации недостаточно. Не выдумывай факты."
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Контекст:\n{context}\n\nВопрос: {question}"},
        ]
        answer = provider.generate(messages, decision.model)
        return answer, decision, False

    def complete(self, prompt: str, model: str | None = None) -> str:
        provider = self.active_provider
        if not provider.is_available():
            raise RuntimeError("LLM провайдер недоступен")
        chosen = model or provider.list_models()[0]
        return provider.generate(
            [{"role": "user", "content": prompt}],
            chosen,
        )
