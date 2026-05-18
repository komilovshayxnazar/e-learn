from typing import List, Optional, Any
import json

import redis.asyncio as aioredis

from app.core.config import settings


class LeaderboardService:
    """
    Real-time leaderboard service using Redis Sorted Sets (ZSET).
    Provides O(log(N)) performance for rank queries.
    """

    SCHOOL_LEADERBOARD_KEY = "leaderboard:school:{}"
    NATIONAL_LEADERBOARD_KEY = "leaderboard:national"

    def __init__(self):
        self.redis_url = settings.REDIS_URL
        self._client: Optional[aioredis.Redis] = None

    async def _get_client(self) -> aioredis.Redis:
        if self._client is None:
            self._client = aioredis.from_url(self.redis_url, decode_responses=True)
        return self._client

    async def update_score(
        self, user_id: str, school_id: str, full_name: str, score: float
    ) -> None:
        """
        Update a user's score in both school and national leaderboards.
        Uses ZINCRBY to accumulate scores over time.
        """
        client = await self._get_client()

        # Store user metadata so we can display names in leaderboard
        user_meta_key = f"user:meta:{user_id}"
        await client.hsetnx(user_meta_key, "full_name", full_name)
        await client.hsetnx(user_meta_key, "school_id", school_id)

        # Update school leaderboard
        school_key = self.SCHOOL_LEADERBOARD_KEY.format(school_id)
        await client.zincrby(school_key, score, user_id)
        await client.expire(school_key, 86400)  # 24h TTL

        # Update national leaderboard
        await client.zincrby(self.NATIONAL_LEADERBOARD_KEY, score, user_id)
        await client.expire(self.NATIONAL_LEADERBOARD_KEY, 86400)

    async def get_school_leaderboard(
        self, school_id: str, limit: int = 100
    ) -> List[dict]:
        """Get top N students in a school, ranked by score descending."""
        client = await self._get_client()
        school_key = self.SCHOOL_LEADERBOARD_KEY.format(school_id)

        # ZREVRANGE returns members sorted by score descending
        results = await client.zrevrange(school_key, 0, limit - 1, withscores=True)

        return await self._format_leaderboard_entries(results, client)

    async def get_national_leaderboard(self, limit: int = 100) -> List[dict]:
        """Get top N students nationally, ranked by score descending."""
        client = await self._get_client()

        results = await client.zrevrange(
            self.NATIONAL_LEADERBOARD_KEY, 0, limit - 1, withscores=True
        )

        return await self._format_leaderboard_entries(results, client)

    async def _format_leaderboard_entries(
        self, results: List[tuple], client: aioredis.Redis
    ) -> List[dict]:
        """Format Redis ZSET results into leaderboard entries with user metadata."""
        entries = []
        for rank, (user_id, score) in enumerate(results, start=1):
            user_meta_key = f"user:meta:{user_id}"
            meta = await client.hgetall(user_meta_key)
            entries.append({
                "user_id": user_id,
                "full_name": meta.get("full_name", "Unknown"),
                "score": round(float(score), 2),
                "rank": rank,
            })
        return entries

    async def get_user_rank(self, user_id: str, school_id: str) -> Optional[int]:
        """Get a specific user's rank in their school."""
        client = await self._get_client()
        school_key = self.SCHOOL_LEADERBOARD_KEY.format(school_id)

        rank = await client.zrevrank(school_key, user_id)
        if rank is not None:
            return rank + 1  # Convert 0-based to 1-based rank
        return None