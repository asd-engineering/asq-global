"""
backend.server_utils.setup_x_forwarded
"""

from aiohttp import web
from aiohttp_remotes import ForwardedRelaxed, setup as setup_forwarded


async def setup_x_forwarded(app: web.Application) -> None:
    """
    Let aiohttp use real `X-Forwarded` headers (which are behind the proxy).
    https://aiohttp-remotes.readthedocs.io/en/stable/api.html#setup
    """

    await setup_forwarded(app, ForwardedRelaxed())
