"""
backend.server_utils.setup_scheduler
"""

from aiohttp import web
from aiojobs import create_scheduler


async def setup_scheduler(app: web.Application) -> None:
    """
    Setup scheduler.
    Setup aiojobs to multiple concurrent calls to the handler.
    https://github.com/aio-libs/aiohttp/issues/2098
    """

    app['AIOJOBS_SCHEDULER'] = await create_scheduler()


async def destroy_scheduler(app: web.Application) -> None:
    """
    Destroy scheduler.
    """

    await app['AIOJOBS_SCHEDULER'].close()
