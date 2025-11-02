"""
backend.server_utils.setup_persistent_connection
"""

from typing import AsyncGenerator, Any, Dict, Union

from aiohttp import web
from asyncpg import InterfaceError
from asyncpg.pool import PoolConnectionProxy
from buildpg import asyncpg

from backend.main import settings, logger
from backend.main.settings import get_postgres_url
from backend.utils.listener import DatabasePgNotifyListener


PG_URL = get_postgres_url(settings)


async def get_persistent_connection(
    app: web.Application,
) -> PoolConnectionProxy:
    """
    The helper manager for persistent connection.
    Validates the current persistent connection viability.
    If the connection is closed, it opens new connection
    and saves it as a new persistent connection to the `app`.
    """

    conn = app.get('PERSISTENT_DB_CONNECTION')

    try:
        if conn and conn.is_closed():
            raise InterfaceError('Connection is closed')
        elif not conn:
            raise InterfaceError('Connection is not established')
    except Exception as e:
        logger.warning(e)
        logger.info('Establishing new persistent connection')
        conn = await asyncpg.connect_b(get_postgres_url(settings))
        app['PERSISTENT_DB_CONNECTION'] = conn

        listener = DatabasePgNotifyListener(conn=conn, app=app)
        app['DB_LISTENER'] = listener

        await listener.add_listeners()

    return conn


async def setup_persistent_connection(
    app: web.Application,
    pg_url: Union[str, Dict[str, Any]] = PG_URL,
) -> AsyncGenerator:
    """
    Asynchronous generator with an explicit connection to the database, which is used as a persistent connection
    (for example, for database listeners).
    Can be reused anywhere where the `app` is reachable.
    Code after `yield` is executed on a server cleanup hook.
    """

    conn = await get_persistent_connection(app)

    yield

    try:
        listener = app['DB_LISTENER']
        await listener.remove_listeners()
        await conn.close()
        logger.info('Persistent connection closed')
    except Exception as e:
        logger.warning(e)


async def close_persistent_connection(app: web.Application) -> None:
    """
    Close persistent connection.
    """

    try:
        await app['PERSISTENT_DB_CONNECTION'].close()
        logger.info('Persistent connection closed')
    except Exception as e:
        logger.warning(e)
