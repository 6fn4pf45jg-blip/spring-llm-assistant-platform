from abc import ABC, abstractmethod
from pathlib import Path

from ..core.config import (
    GIGACHAT_CA_BUNDLE,
    GIGACHAT_CREDENTIALS,
    GIGACHAT_MODEL,
    GIGACHAT_SCOPE,
    LLM_API_KEY,
    LLM_BASE_URL,
    LLM_CHEAP_MODEL,
    LLM_EXPENSIVE_MODEL,
    LLM_PROVIDER,
)


class LLMProvider(ABC):
    name: str

    @abstractmethod
    def is_available(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def list_models(self) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def generate(self, messages: list[dict], model: str) -> str:
        raise NotImplementedError


class OpenAICompatibleProvider(LLMProvider):
    name = "openai"

    def __init__(self):
        self.api_key = LLM_API_KEY
        self.base_url = LLM_BASE_URL
        self.client = None
        if self.api_key:
            from openai import OpenAI

            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def is_available(self) -> bool:
        return self.client is not None

    def list_models(self) -> list[str]:
        models = [LLM_CHEAP_MODEL]
        if LLM_EXPENSIVE_MODEL not in models:
            models.append(LLM_EXPENSIVE_MODEL)
        return models

    def generate(self, messages: list[dict], model: str) -> str:
        response = self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.1,
        )
        return response.choices[0].message.content or ""


class GigaChatProvider(LLMProvider):
    name = "gigachat"

    def __init__(self):
        self.credentials = GIGACHAT_CREDENTIALS
        self.scope = GIGACHAT_SCOPE
        self.model = GIGACHAT_MODEL
        self.ca_bundle = GIGACHAT_CA_BUNDLE

    def is_available(self) -> bool:
        return bool(self.credentials)

    def list_models(self) -> list[str]:
        return [self.model]

    def _client_kwargs(self) -> dict:
        kwargs = {
            "credentials": self.credentials,
            "scope": self.scope,
            "verify_ssl_certs": True,
        }
        if Path(self.ca_bundle).is_file():
            kwargs["ca_bundle_file"] = self.ca_bundle
        return kwargs

    def generate(self, messages: list[dict], model: str) -> str:
        from gigachat import GigaChat
        from gigachat.models import Chat, Messages, MessagesRole

        role_map = {
            "system": MessagesRole.SYSTEM,
            "user": MessagesRole.USER,
            "assistant": MessagesRole.ASSISTANT,
        }
        payload = Chat(
            model=model or self.model,
            messages=[
                Messages(role=role_map[item["role"]], content=item["content"])
                for item in messages
            ],
            temperature=0.1,
        )
        with GigaChat(**self._client_kwargs()) as client:
            response = client.chat(payload)
        return response.choices[0].message.content or ""


def build_providers() -> dict[str, LLMProvider]:
    providers: dict[str, LLMProvider] = {
        "openai": OpenAICompatibleProvider(),
        "gigachat": GigaChatProvider(),
    }
    return providers


def default_provider_name(providers: dict[str, LLMProvider]) -> str:
    requested = LLM_PROVIDER.lower()
    if requested in providers and providers[requested].is_available():
        return requested
    for name, provider in providers.items():
        if provider.is_available():
            return name
    return requested
