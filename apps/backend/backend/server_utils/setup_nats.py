"""
backend.server_utils.setup_nats
"""

from aiohttp import web

from backend.nats_node.node import NatsNode


async def setup_nats(app: web.Application) -> None:
    """
    Setup NATS node.
    """

    nats = await NatsNode(app).start()
    app['nats'] = nats


async def destroy_nats(app: web.Application) -> None:
    """
    Destroy NATS node.
    """

    await app['nats'].drain()
