from app.db.models import AIRun
from app.db.session import SessionFactory
from sqlalchemy import desc, select


class AIRunRepository:
    async def add_run(
        self,
        *,
        user_id: int,
        project_id: int,
        provider: str,
        model: str,
        purpose: str,
        estimated_input_tokens: int,
        estimated_output_tokens: int,
        degraded: bool,
        error: str | None = None,
    ) -> None:
        async with SessionFactory() as session:
            session.add(
                AIRun(
                    user_id=user_id,
                    project_id=project_id,
                    provider=provider,
                    model=model,
                    purpose=purpose,
                    estimated_input_tokens=estimated_input_tokens,
                    estimated_output_tokens=estimated_output_tokens,
                    degraded=degraded,
                    error=error,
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
    ) -> list[AIRun]:
        async with SessionFactory() as session:
            if project_id is not None:
                stmt = select(AIRun).where(AIRun.project_id == project_id)
                if member_user_id is not None:
                    stmt = stmt.where(AIRun.user_id == member_user_id)
            else:
                stmt = select(AIRun).where(AIRun.user_id == user_id)
            result = await session.execute(stmt.order_by(desc(AIRun.id)).offset(offset).limit(limit))
            return list(result.scalars().all())


ai_run_repository = AIRunRepository()
