from fastapi import APIRouter, Depends, HTTPException, status

from app.db.models import User
from app.modules.auth.dependencies import get_current_user
from app.modules.ai.budget import TokenBudgetExceeded
from app.modules.ai.providers import AIProviderError
from app.modules.ai.repository import ai_run_repository
from app.modules.ai.schemas import AIRunItem, ChatRequest, ChatResponse
from app.modules.ai.service import ai_orchestrator
from app.modules.projects.dependencies import assert_project_role

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, current_user: User = Depends(get_current_user)) -> ChatResponse:
    try:
        await assert_project_role(
            user_id=current_user.id,
            project_id=request.project_id,
            allowed_roles={"owner", "editor"},
        )
        scoped_request = request.model_copy(update={"user_id": current_user.id})
        return await ai_orchestrator.chat(scoped_request)
    except TokenBudgetExceeded as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/runs", response_model=list[AIRunItem])
async def list_runs(
    limit: int = 20,
    offset: int = 0,
    project_id: int | None = None,
    member_user_id: int | None = None,
    current_user: User = Depends(get_current_user),
) -> list[AIRunItem]:
    if project_id is not None:
        await assert_project_role(
            user_id=current_user.id,
            project_id=project_id,
            allowed_roles={"owner", "editor", "viewer"},
        )
    rows = await ai_run_repository.list_runs(
        user_id=current_user.id,
        project_id=project_id,
        member_user_id=member_user_id,
        limit=min(max(limit, 1), 100),
        offset=max(offset, 0),
    )
    return [
        AIRunItem(
            id=row.id,
            user_id=row.user_id,
            project_id=row.project_id,
            provider=row.provider,
            model=row.model,
            purpose=row.purpose,
            estimated_input_tokens=row.estimated_input_tokens,
            estimated_output_tokens=row.estimated_output_tokens,
            degraded=row.degraded,
            error=row.error,
            created_at=row.created_at,
        )
        for row in rows
    ]
