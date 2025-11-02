"""
backend.server_utils.setup_blacklist
"""

from aiohttp import web

from backend.utils.blacklist import BlacklistState


async def setup_blacklist(app: web.Application) -> None:
    """
    Initialize global blacklist state class
    """

    await BlacklistState().populate(app)
