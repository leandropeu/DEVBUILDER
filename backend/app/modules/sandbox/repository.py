from app.db.models import SandboxRun
from app.db.session import SessionFactory
from sqlalchemy import desc, select


class SandboxRunRepository:
    async def add_run(
        self,
        *,
        user_id: int,
        project_id: int,
        language: str,
        exit_code: int,
        timed_out: bool,
        stdout: str,
        stderr: str,
    ) -> None:
        async with SessionFactory() as session:
            session.add(
                SandboxRun(
                    user_id=user_id,
                    project_id=project_id,
                    language=language,
                    exit_code=exit_code,
                    timed_out=timed_out,
                    stdout=stdout,
                    stderr=stderr,
                )
            )
            await session.commit()

    async def list_runs(
        self,
        *,
        user_id: int,
        project_id: int | None = None,
        member_user_id: int | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[SandboxRun]:
        async with SessionFactory() as session:
            if project_id is not None:
                stmt = select(SandboxRun).where(SandboxRun.project_id == project_id)
                if member_user_id is not None:
                    stmt = stmt.where(SandboxRun.user_id == member_user_id)
            else:
                stmt = select(SandboxRun).where(SandboxRun.user_id == user_id)
            result = await session.execute(stmt.order_by(desc(SandboxRun.id)).offset(offset).limit(limit))
            return list(result.scalars().all())


sandbox_run_repository = SandboxRunRepository()
