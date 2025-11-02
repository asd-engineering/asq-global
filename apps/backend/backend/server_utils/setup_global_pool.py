"""
backend.server_utils.setup_global_pool
"""

from typing import AsyncGenerator

from aiohttp import web

from backend.apps.database.stores.setup_pool import setup_pool


async def setup_global_pool(app: web.Application) -> AsyncGenerator:
    """
    Set the database connections pool as application storage key.
    """

    app['pool'] = await setup_pool()

    yield
