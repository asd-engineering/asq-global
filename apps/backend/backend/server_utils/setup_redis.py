"""
backend.server_utils.setup_redis
"""

import aioredis
from aiohttp import web

from backend.main import settings, logger


def setup_redis(app: web.Application) -> None:
    """
    Setup Redis connections pool
    """

    url = f"redis://{settings.REDIS['host']}:{settings.REDIS['port']}/{settings.REDIS['db']}"

    try:
        app['redis'] = aioredis.from_url(
            url, encoding='utf-8', decode_responses=True
        )
    except Exception as exc:
        logger.critical(exc)


async def destroy_redis(app: web.Application) -> None:
    """
    Close Redis connection.
    """

    await app['redis'].close()
