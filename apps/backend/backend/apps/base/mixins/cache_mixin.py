"""
backend.apps.base.mixins.cache_mixin
"""

import json
from typing import Any, Optional, Union, Dict, List

from aioredis.client import Redis

from backend.main import logger


class CacheMixin:
    """
    Helper mixin in charge of caching the results of the endpoint execution.
    Methods:
    - get_cached_result: Getting the cached result of the endpoint execution
    - cache_result: Cache the result of the endpoint execution
    - invalidate_cache: Invalidate the cache for the given key pattern
    """

    @staticmethod
    async def get_cached_result(cache: Redis, key: str) -> Any:
        """
        Getting the cached result of the endpoint execution
        """

        if not all([cache, key]):
            return

        try:
            result = await cache.get(key)
            if result:
                return json.loads(result)
        except Exception as exc:
            logger.error(
                f'Error while getting cached result for key {key}: {exc}'
            )

    @staticmethod
    async def cache_result(
        cache: Redis,
        key: str,
        target: Union[
            str,
            Dict[str, Any],
            List[Any],
        ],
        ttl: Optional[int] = None,
    ) -> None:
        """
        Cache the result of the endpoint execution
        """

        if not all([target, cache, key]):
            return

        if not target:
            return

        try:
            if ttl:
                await cache.setex(key, ttl, json.dumps(target))
            else:
                await cache.set(key, json.dumps(target))
        except Exception as exc:
            logger.error(f'Error while caching result for key {key}: {exc}')

    @staticmethod
    async def invalidate_cache(cache: Redis, key_pattern: str) -> None:
        """
        Invalidate the cache for the given key pattern.
        It removes all keys from Redis that match the pattern.
        """

        if not all([cache, key_pattern]):
            return

        # Create a cursor for iteration
        cursor = b'0'  # SCAN iteration starts with cursor "0"

        try:
            while cursor:
                # Use SCAN to find keys by pattern, starting from the last cursor position
                cursor, keys = await cache.scan(
                    cursor=cursor, match=key_pattern, count=100
                )
                # If keys are found, delete them
                if keys:
                    await cache.delete(*keys)
        except Exception as exc:
            logger.error(
                f'Error while invalidating cache for key pattern {key_pattern}: {exc}'
            )
