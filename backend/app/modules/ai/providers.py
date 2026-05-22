from dataclasses import dataclass
from typing import Protocol

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.modules.ai.schemas import ChatMessage


class AIProviderError(RuntimeError):
    pass


@dataclass(frozen=True)
class ProviderResponse:
    provider: str
    model: str
    content: str
    estimated_output_tokens: int


class AIProvider(Protocol):
    name: str
    model: str

    async def chat(
        self,
        messages: list[ChatMessage],
        max_tokens: int,
        temperature: float,
    ) -> ProviderResponse:
        raise NotImplementedError


class OpenAICompatibleProvider:
    def __init__(self, name: str, base_url: str, api_key: str, model: str) -> None:
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    async def chat(
        self,
        messages: list[ChatMessage],
        max_tokens: int,
        temperature: float,
    ) -> ProviderResponse:
        if not self.enabled:
            raise AIProviderError(f"Provider {self.name} is not configured")

        return await self._chat_with_retry(messages, max_tokens, temperature)

    @retry(
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.TransportError, AIProviderError)),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
        stop=stop_after_attempt(settings.ai_max_retries + 1),
        reraise=True,
    )
    async def _chat_with_retry(
        self,
        messages: list[ChatMessage],
        max_tokens: int,
        temperature: float,
    ) -> ProviderResponse:
        payload = {
            "model": self.model,
            "messages": [message.model_dump() for message in messages],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        async with httpx.AsyncClient(timeout=settings.ai_request_timeout_seconds) as client:
            response = await client.post(
                f"{self.base_url}/v1/chat/completions",
                json=payload,
                headers=headers,
            )

        if response.status_code >= 500:
            raise AIProviderError(f"{self.name} temporary failure: {response.status_code}")
        if response.status_code >= 400:
            raise AIProviderError(f"{self.name} rejected request: {response.text[:500]}")

        data = response.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise AIProviderError(f"{self.name} returned an invalid response") from exc

        usage = data.get("usage") or {}
        return ProviderResponse(
            provider=self.name,
            model=self.model,
            content=content,
            estimated_output_tokens=int(usage.get("completion_tokens") or estimate_tokens(content)),
        )


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def build_default_providers() -> list[OpenAICompatibleProvider]:
    return [
        OpenAICompatibleProvider(
            name="deepseek",
            base_url=settings.deepseek_base_url,
            api_key=settings.deepseek_api_key,
            model=settings.deepseek_model,
        ),
        OpenAICompatibleProvider(
            name="openai",
            base_url=settings.openai_base_url,
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        ),
    ]

