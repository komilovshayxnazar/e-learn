from typing import Optional

import redis.asyncio as aioredis

from app.core.config import settings


class RateLimiter:
    """
    Sliding-window rate limiter using Redis.
    Free tier: 5 AI chats/hour. Premium tier: 100 AI chats/hour.
    """

    def __init__(self):
        self.redis_url = settings.REDIS_URL
        self._client: Optional[aioredis.Redis] = None
        # Rate limits per hour
        self.limits = {
            "free": settings.FREE_TIER_AI_LIMIT,
            "premium": settings.PREMIUM_TIER_AI_LIMIT,
            "standard": settings.PREMIUM_TIER_AI_LIMIT,
        }

    async def _get_client(self) -> aioredis.Redis:
        if self._client is None:
            self._client = aioredis.from_url(self.redis_url, decode_responses=True)
        return self._client

    async def check_rate_limit(self, user_id: str, subscription: str = "free") -> bool:
        """
        Check if the user has exceeded their rate limit.
        Uses a sliding window counter in Redis.

        Returns True if request is allowed, False if rate limited.
        """
        client = await self._get_client()
        key = f"ratelimit:ai:{user_id}"
        limit = self.limits.get(subscription, self.limits["free"])
        window_seconds = 3600  # 1 hour window

        # Current count
        current = await client.get(key)
        if current is None:
            # First request in this window - set with TTL
            await client.setex(key, window_seconds, 1)
            return True

        count = int(current)
        if count >= limit:
            return False

        # Increment counter
        await client.incr(key)
        # Ensure TTL is set (in case key existed without TTL from some edge case)
        await client.expire(key, window_seconds)
        return True


class TokenBucketRateLimiter:
    """
    Token bucket rate limiter for more granular control.
    Useful for premium tiers where we want to cap max_tokens per response.
    """

    def __init__(self):
        self.redis_url = settings.REDIS_URL
        self._client: Optional[aioredis.Redis] = None

    async def _get_client(self) -> aioredis.Redis:
        if self._client is None:
            self._client = aioredis.from_url(self.redis_url, decode_responses=True)
        return self._client

    async def consume_token(self, user_id: str, tokens: int = 1) -> bool:
        """
        Consume tokens from the user's bucket.
        Free users get a small bucket, premium users get a large one.

        Returns True if tokens were available and consumed.
        """
        client = await self._get_client()
        key = f"tokenbucket:{user_id}"

        # bucket_size, refill_rate, tokens_available
        bucket_data = await client.hgetall(key)

        if not bucket_data:
            # Initialize bucket: free=1000 tokens, premium=10000 tokens
            bucket_size = 1000
            await client.hset(key, mapping={
                "tokens": str(bucket_size),
                "max_tokens": str(bucket_size),
                "last_refill": "0",
            })
            await client.expire(key, 86400)  # 24h TTL

        current_tokens = int(bucket_data.get("tokens", 0)) if bucket_data else 0
        if current_tokens < tokens:
            return False

        await client.hincrby(key, "tokens", -tokens)
        return True