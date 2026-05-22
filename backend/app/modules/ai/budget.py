from datetime import UTC, datetime, timedelta

from redis.exceptions import RedisError

from app.core.config import settings
from app.core.redis_client import redis_client


class TokenBudgetExceeded(RuntimeError):
    pass


class RedisTokenBudget:
    """Daily token budget guard using Redis counters."""

    def __init__(self, daily_limit: int) -> None:
        self.daily_limit = daily_limit

    async def reserve(self, estimated_tokens: int, *, user_id: int, project_id: int) -> None:
        key = self._daily_key(user_id=user_id, project_id=project_id)
        try:
            used_tokens = await redis_client.incrby(key, estimated_tokens)
            if used_tokens == estimated_tokens:
                ttl = self._seconds_until_tomorrow_utc()
                await redis_client.expire(key, ttl)
            if used_tokens > self.daily_limit:
                await redis_client.decrby(key, estimated_tokens)
                raise TokenBudgetExceeded("Daily AI token budget exceeded")
        except RedisError as exc:
            raise TokenBudgetExceeded(f"Token budget check failed: {exc}") from exc

    def _daily_key(self, *, user_id: int, project_id: int) -> str:
        today = datetime.now(UTC).strftime("%Y%m%d")
        return f"devbuilder:ai_tokens:{today}:user:{user_id}:project:{project_id}"

    def _seconds_until_tomorrow_utc(self) -> int:
        now = datetime.now(UTC)
        tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        return int((tomorrow - now).total_seconds())


token_budget = RedisTokenBudget(settings.ai_daily_token_budget)
