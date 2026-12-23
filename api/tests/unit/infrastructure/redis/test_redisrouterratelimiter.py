from fastapi import BackgroundTasks
import pytest
from redis.asyncio import ConnectionPool

from api.domain.plan.entities import PlanPolicy
from api.infrastructure.configuration import LimitingStrategy
from api.infrastructure.redis import RedisRouterRateLimiter

UNREACHABLE_REDIS_URL = "redis://127.0.0.1:1"


@pytest.fixture
def unreachable_redis_pool() -> ConnectionPool:
    pool = ConnectionPool.from_url(UNREACHABLE_REDIS_URL)
    pool.url = UNREACHABLE_REDIS_URL
    return pool


@pytest.mark.asyncio
@pytest.mark.parametrize("strategy", list(LimitingStrategy))
async def test_should_report_the_full_limits_as_remaining_when_redis_is_unreachable(unreachable_redis_pool, strategy):
    # Arrange
    rate_limiter = RedisRouterRateLimiter(
        background_tasks=BackgroundTasks(), redis_pool=unreachable_redis_pool, strategy=strategy, cached_tokens_discount=0.8
    )
    policy = PlanPolicy(router_id=1, rpm=10, rpd=100, tpm=1000, tpd=10000)

    # Act
    state = await rate_limiter.get_rate_limit_state(user_id=1, router_policy=policy)

    # Assert
    assert (state.rpm.value, state.rpm.remaining) == (10, 10)
    assert (state.rpd.value, state.rpd.remaining) == (100, 100)
    assert (state.tpm.value, state.tpm.remaining) == (1000, 1000)
    assert (state.tpd.value, state.tpd.remaining) == (10000, 10000)
    assert state.exceeded_limits(prompt_tokens=500) == []
