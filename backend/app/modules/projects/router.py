from fastapi import APIRouter, Depends, HTTPException, status

from app.db.models import User
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.repository import user_repository
from app.modules.projects.dependencies import assert_project_role
from app.modules.projects.repository import project_repository
from app.modules.projects.schemas import (
    AddProjectMemberRequest,
    CreateProjectRequest,
    ProjectItem,
    ProjectMemberItem,
    UpdateProjectMemberRoleRequest,
)

router = APIRouter()


@router.post("", response_model=ProjectItem)
async def create_project(
    request: CreateProjectRequest,
    current_user: User = Depends(get_current_user),
) -> ProjectItem:
    project = await project_repository.create_for_owner(owner_user_id=current_user.id, name=request.name)
    return ProjectItem(id=project.id, name=project.name, role="owner")


@router.get("", response_model=list[ProjectItem])
async def list_projects(current_user: User = Depends(get_current_user)) -> list[ProjectItem]:
    items = await project_repository.list_for_user(current_user.id)
    return [ProjectItem(id=project.id, name=project.name, role=role) for project, role in items]


@router.get("/{project_id}/members", response_model=list[ProjectMemberItem])
async def list_project_members(
    project_id: int,
    current_user: User = Depends(get_current_user),
) -> list[ProjectMemberItem]:
    await assert_project_role(user_id=current_user.id, project_id=project_id, allowed_roles={"owner", "editor", "viewer"})
    rows = await project_repository.list_members(project_id=project_id)
    return [ProjectMemberItem(user_id=user_id, email=email, role=role) for user_id, email, role in rows]


@router.post("/{project_id}/members", response_model=ProjectMemberItem)
async def add_project_member(
    project_id: int,
    request: AddProjectMemberRequest,
    current_user: User = Depends(get_current_user),
) -> ProjectMemberItem:
    await assert_project_role(user_id=current_user.id, project_id=project_id, allowed_roles={"owner"})
    user = await user_repository.get_by_email(request.email)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    await project_repository.add_or_update_member(project_id=project_id, user_id=user.id, role=request.role)
    return ProjectMemberItem(user_id=user.id, email=user.email, role=request.role)


@router.delete("/{project_id}/members/{member_user_id}")
async def remove_project_member(
    project_id: int,
    member_user_id: int,
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    await assert_project_role(user_id=current_user.id, project_id=project_id, allowed_roles={"owner"})
    if member_user_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Owner cannot remove itself")
    removed = await project_repository.remove_member(project_id=project_id, user_id=member_user_id)
    if removed == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
    return {"status": "ok"}


@router.patch("/{project_id}/members/{member_user_id}", response_model=ProjectMemberItem)
async def update_project_member_role(
    project_id: int,
    member_user_id: int,
    request: UpdateProjectMemberRoleRequest,
    current_user: User = Depends(get_current_user),
) -> ProjectMemberItem:
    await assert_project_role(user_id=current_user.id, project_id=project_id, allowed_roles={"owner"})
    if member_user_id == current_user.id and request.role != "owner":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Owner cannot downgrade itself")
    user = await user_repository.get_by_id(member_user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    await project_repository.add_or_update_member(project_id=project_id, user_id=member_user_id, role=request.role)
    return ProjectMemberItem(user_id=user.id, email=user.email, role=request.role)
