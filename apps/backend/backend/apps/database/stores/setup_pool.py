"""
backend.apps.database.stores.setup_pool
"""

import asyncio
import json

from buildpg import asyncpg

from backend.main import logger
from backend.main import settings
from backend.main.settings import get_postgres_url


async def setup_pool(connection_dns: str = ''):
    pg_url = get_postgres_url(settings)

    if connection_dns:
        pg_url = connection_dns

    async def _init_connection(connection):
        """
        Set custom encoding/decoding codecs to the global pool
        """
        _json_encoder_decoder = {'encoder': json.dumps, 'decoder': json.loads}
        _codecs = {
            'json': _json_encoder_decoder,
            'jsonb': _json_encoder_decoder,
        }

        for _typename, _callable_dict in _codecs.items():
            await connection.set_type_codec(
                _typename,
                encoder=_callable_dict.get('encoder'),
                decoder=_callable_dict.get('decoder'),
                schema='pg_catalog',
            )

    try:
        # https://www.enterprisedb.com/postgres-tutorials/
        # why-you-should-use-connection-pooling-when-setting-maxconnections-postgres

        return await asyncpg.create_pool_b(
            pg_url,
            min_size=settings.DATABASE['pool_min'],
            max_size=settings.DATABASE['pool_max'],
            loop=asyncio.get_event_loop(),
            init=_init_connection,
        )
    except Exception as e:
        logger.error(f'"setup_pool" raised an error: {e}')
