from sqlalchemy import delete, select

from app.db.models import Project, ProjectMembership, User
from app.db.session import SessionFactory


class ProjectRepository:
    async def create_for_owner(self, *, owner_user_id: int, name: str) -> Project:
        async with SessionFactory() as session:
            project = Project(name=name, owner_user_id=owner_user_id)
            session.add(project)
            await session.flush()
            session.add(
                ProjectMembership(
                    project_id=project.id,
                    user_id=owner_user_id,
                    role="owner",
                )
            )
            await session.commit()
            await session.refresh(project)
            return project

    async def list_for_user(self, user_id: int) -> list[tuple[Project, str]]:
        async with SessionFactory() as session:
            result = await session.execute(
                select(Project, ProjectMembership.role)
                .join(ProjectMembership, ProjectMembership.project_id == Project.id)
                .where(ProjectMembership.user_id == user_id)
                .order_by(Project.id.desc())
            )
            return [(row[0], row[1]) for row in result.all()]

    async def user_has_access(self, *, user_id: int, project_id: int) -> bool:
        async with SessionFactory() as session:
            result = await session.execute(
                select(ProjectMembership.id).where(
                    ProjectMembership.user_id == user_id,
                    ProjectMembership.project_id == project_id,
                )
            )
            return result.scalar_one_or_none() is not None

    async def get_membership_role(self, *, user_id: int, project_id: int) -> str | None:
        async with SessionFactory() as session:
            result = await session.execute(
                select(ProjectMembership.role).where(
                    ProjectMembership.user_id == user_id,
                    ProjectMembership.project_id == project_id,
                )
            )
            return result.scalar_one_or_none()

    async def list_members(self, *, project_id: int) -> list[tuple[int, str, str]]:
        async with SessionFactory() as session:
            result = await session.execute(
                select(User.id, User.email, ProjectMembership.role)
                .join(ProjectMembership, ProjectMembership.user_id == User.id)
                .where(ProjectMembership.project_id == project_id)
                .order_by(User.id.asc())
            )
            return [(row[0], row[1], row[2]) for row in result.all()]

    async def add_or_update_member(self, *, project_id: int, user_id: int, role: str) -> None:
        async with SessionFactory() as session:
            existing = await session.execute(
                select(ProjectMembership).where(
                    ProjectMembership.project_id == project_id,
                    ProjectMembership.user_id == user_id,
                )
            )
            membership = existing.scalar_one_or_none()
            if membership is None:
                session.add(ProjectMembership(project_id=project_id, user_id=user_id, role=role))
            else:
                membership.role = role
            await session.commit()

    async def remove_member(self, *, project_id: int, user_id: int) -> int:
        async with SessionFactory() as session:
            result = await session.execute(
                delete(ProjectMembership).where(
                    ProjectMembership.project_id == project_id,
                    ProjectMembership.user_id == user_id,
                )
            )
            await session.commit()
            return result.rowcount or 0


project_repository = ProjectRepository()
