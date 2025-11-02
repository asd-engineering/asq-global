"""
backend.server_utils.setup_background_tasks
"""

from aiohttp import web

from backend.main import settings
from backend.utils.misc import (
    sync_existing_accounts_with_chat_api,
    warm_up_cache,
)


async def setup_background_tasks(app: web.Application) -> None:
    """
    Start background tasks to run along with the application’s request handler.
    """

    if settings.SYNC_CHAT:
        await sync_existing_accounts_with_chat_api(app)

    try:
        await warm_up_cache(app)
    except Exception as exc:
        app.logger.error(f'Error while warming up cache: {exc}')


async def destroy_background_tasks(app: web.Application) -> None:
    """
    Cancel background tasks.
    """

    pass
