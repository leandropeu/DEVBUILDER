import structlog

from app.core.config import settings
from app.modules.ai.budget import TokenBudgetExceeded, token_budget
from app.modules.ai.providers import AIProvider, AIProviderError, build_default_providers, estimate_tokens
from app.modules.ai.repository import ai_run_repository
from app.modules.ai.schemas import ChatRequest, ChatResponse

logger = structlog.get_logger()


class AIOrchestrator:
    def __init__(self, providers: list[AIProvider], run_repository=ai_run_repository, budget_guard=token_budget) -> None:
        self.providers = providers
        self.run_repository = run_repository
        self.budget_guard = budget_guard

    async def chat(self, request: ChatRequest) -> ChatResponse:
        if request.user_id is None:
            raise AIProviderError("Missing authenticated user context")
        estimated_input_tokens = sum(estimate_tokens(message.content) for message in request.messages)
        await self.budget_guard.reserve(
            estimated_input_tokens + request.max_tokens,
            user_id=request.user_id,
            project_id=request.project_id,
        )

        if settings.ai_mock_mode:
            return await self._chat_mock(request, estimated_input_tokens)

        ordered_providers = self._order_providers(request.preferred_provider)
        errors: list[str] = []

        for index, provider in enumerate(ordered_providers):
            try:
                result = await provider.chat(
                    messages=request.messages,
                    max_tokens=request.max_tokens,
                    temperature=request.temperature,
                )
                logger.info(
                    "ai.chat.completed",
                    provider=result.provider,
                    model=result.model,
                    purpose=request.purpose,
                    degraded=index > 0,
                )
                await self.run_repository.add_run(
                    user_id=request.user_id,
                    project_id=request.project_id,
                    provider=result.provider,
                    model=result.model,
                    purpose=request.purpose,
                    estimated_input_tokens=estimated_input_tokens,
                    estimated_output_tokens=result.estimated_output_tokens,
                    degraded=index > 0,
                )
                return ChatResponse(
                    provider=result.provider,
                    model=result.model,
                    content=result.content,
                    estimated_input_tokens=estimated_input_tokens,
                    estimated_output_tokens=result.estimated_output_tokens,
                    degraded=index > 0,
                )
            except (AIProviderError, TokenBudgetExceeded) as exc:
                errors.append(f"{provider.name}: {exc}")
                logger.warning("ai.chat.provider_failed", provider=provider.name, error=str(exc))

        failure_detail = "All AI providers failed: " + " | ".join(errors)
        await self.run_repository.add_run(
            user_id=request.user_id,
            project_id=request.project_id,
            provider="none",
            model="none",
            purpose=request.purpose,
            estimated_input_tokens=estimated_input_tokens,
            estimated_output_tokens=0,
            degraded=True,
            error=failure_detail,
        )
        raise AIProviderError(failure_detail)

    async def _chat_mock(self, request: ChatRequest, estimated_input_tokens: int) -> ChatResponse:
        last_user = next((m.content for m in reversed(request.messages) if m.role == "user"), "")
        content = (
            "MODO MOCK ATIVO\n"
            "Nenhum provedor externo foi chamado.\n"
            f"prompt: {last_user[:400]}"
        )
        output_tokens = estimate_tokens(content)
        await self.run_repository.add_run(
            user_id=request.user_id,
            project_id=request.project_id,
            provider="mock",
            model="mock-local-v1",
            purpose=request.purpose,
            estimated_input_tokens=estimated_input_tokens,
            estimated_output_tokens=output_tokens,
            degraded=False,
        )
        logger.info(
            "ai.chat.mock_completed",
            project_id=request.project_id,
            purpose=request.purpose,
        )
        return ChatResponse(
            provider="mock",
            model="mock-local-v1",
            content=content,
            estimated_input_tokens=estimated_input_tokens,
            estimated_output_tokens=output_tokens,
            degraded=False,
        )

    def _order_providers(self, preferred_provider: str | None) -> list[AIProvider]:
        if not preferred_provider:
            return self.providers
        preferred = [provider for provider in self.providers if provider.name == preferred_provider]
        remaining = [provider for provider in self.providers if provider.name != preferred_provider]
        return preferred + remaining


ai_orchestrator = AIOrchestrator(build_default_providers())
