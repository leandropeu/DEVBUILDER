from fastapi import HTTPException, status

from app.modules.projects.repository import project_repository


async def assert_project_access(*, user_id: int, project_id: int) -> None:
    if not await project_repository.user_has_access(user_id=user_id, project_id=project_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access to project")


async def get_project_role(*, user_id: int, project_id: int) -> str:
    role = await project_repository.get_membership_role(user_id=user_id, project_id=project_id)
    if role is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access to project")
    return role


async def assert_project_role(*, user_id: int, project_id: int, allowed_roles: set[str]) -> str:
    role = await get_project_role(user_id=user_id, project_id=project_id)
    if role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{role}' cannot perform this action",
        )
    return role
