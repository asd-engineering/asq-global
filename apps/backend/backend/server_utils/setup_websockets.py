"""
backend.server_utils.setup_websockets
"""

from aiohttp import web, WSCloseCode


def setup_websockets(app: web.Application) -> None:
    """
    Setup websockets.
    """

    app['websockets'] = {}


async def close_websockets(app: web.Application) -> None:
    """
    Close websockets.
    """

    for ws_set in app['websockets'].values():
        for ws in ws_set:
            await ws.close(
                code=WSCloseCode.GOING_AWAY, message='Server shutdown'
            )
