from typing import Optional, Any
import json

import redis.asyncio as aioredis

from app.core.config import settings


class CacheService:
    """Redis-based caching service for quizzes and frequently accessed data."""

    def __init__(self):
        self.redis_url = settings.REDIS_URL
        self._client: Optional[aioredis.Redis] = None

    async def get_client(self) -> aioredis.Redis:
        if self._client is None:
            self._client = aioredis.from_url(self.redis_url, decode_responses=True)
        return self._client

    async def get(self, key: str) -> Optional[Any]:
        client = await self.get_client()
        data = await client.get(key)
        if data:
            return json.loads(data)
        return None

    async def set(self, key: str, value: Any, ttl: int = 300) -> None:
        client = await self.get_client()
        await client.set(key, json.dumps(value, default=str), ex=ttl)

    async def delete(self, key: str) -> None:
        client = await self.get_client()
        await client.delete(key)

    async def clear_pattern(self, pattern: str) -> None:
        client = await self.get_client()
        keys = await client.keys(pattern)
        if keys:
            await client.delete(*keys)