from fastapi import APIRouter, Depends, HTTPException, status

from app.db.models import User
from app.modules.auth.dependencies import get_current_user
from app.modules.projects.dependencies import assert_project_role
from app.modules.sandbox.repository import sandbox_run_repository
from app.modules.sandbox.schemas import PythonSandboxRequest, SandboxResult, SandboxRunItem
from app.modules.sandbox.service import SandboxExecutionError, docker_sandbox

router = APIRouter()


@router.post("/python", response_model=SandboxResult)
async def run_python(
    request: PythonSandboxRequest,
    current_user: User = Depends(get_current_user),
) -> SandboxResult:
    try:
        await assert_project_role(
            user_id=current_user.id,
            project_id=request.project_id,
            allowed_roles={"owner", "editor"},
        )
        result = await docker_sandbox.run_python(request.code, request.timeout_seconds)
        await sandbox_run_repository.add_run(
            user_id=current_user.id,
            project_id=request.project_id,
            language="python",
            exit_code=result.exit_code,
            timed_out=result.timed_out,
            stdout=result.stdout,
            stderr=result.stderr,
        )
        return result
    except SandboxExecutionError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Docker CLI is not available to the backend process",
        ) from exc


@router.get("/runs", response_model=list[SandboxRunItem])
async def list_runs(
    limit: int = 20,
    offset: int = 0,
    project_id: int | None = None,
    member_user_id: int | None = None,
    current_user: User = Depends(get_current_user),
) -> list[SandboxRunItem]:
    if project_id is not None:
        await assert_project_role(
            user_id=current_user.id,
            project_id=project_id,
            allowed_roles={"owner", "editor", "viewer"},
        )
    rows = await sandbox_run_repository.list_runs(
        user_id=current_user.id,
        project_id=project_id,
        member_user_id=member_user_id,
        limit=min(max(limit, 1), 100),
        offset=max(offset, 0),
    )
    return [
        SandboxRunItem(
            id=row.id,
            user_id=row.user_id,
            project_id=row.project_id,
            language=row.language,
            exit_code=row.exit_code,
            timed_out=row.timed_out,
            stdout=row.stdout,
            stderr=row.stderr,
            created_at=row.created_at,
        )
        for row in rows
    ]
