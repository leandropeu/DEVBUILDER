import pytest

from app.modules.ai.providers import AIProviderError, ProviderResponse
from app.modules.ai.schemas import ChatMessage, ChatRequest
from app.modules.ai.service import AIOrchestrator


class FailingProvider:
    name = "failing"
    model = "bad-model"

    async def chat(self, messages, max_tokens, temperature):
        raise AIProviderError("boom")


class WorkingProvider:
    name = "working"
    model = "ok-model"

    async def chat(self, messages, max_tokens, temperature):
        return ProviderResponse(
            provider=self.name,
            model=self.model,
            content="ok",
            estimated_output_tokens=1,
        )


class AllowBudget:
    async def reserve(self, estimated_tokens, *, user_id, project_id):
        return None


class InMemoryRunRepo:
    def __init__(self):
        self.rows = []

    async def add_run(self, **kwargs):
        self.rows.append(kwargs)


@pytest.mark.asyncio
async def test_orchestrator_falls_back_to_next_provider():
    run_repo = InMemoryRunRepo()
    orchestrator = AIOrchestrator([FailingProvider(), WorkingProvider()], run_repo, AllowBudget())
    response = await orchestrator.chat(
        ChatRequest(
            user_id=1,
            project_id=1,
            messages=[ChatMessage(role="user", content="hello")],
            max_tokens=10,
        )
    )

    assert response.provider == "working"
    assert response.degraded is True
    assert response.content == "ok"
    assert len(run_repo.rows) == 1
