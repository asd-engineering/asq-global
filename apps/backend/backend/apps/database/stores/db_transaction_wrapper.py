"""
backend.apps.database.stores.db_transaction_wrapper
"""

import traceback
from typing import Callable

import asyncio
from buildpg.asyncpg import Pool

from backend.apps.base.protocols import OutroProtocol
from backend.main import logger
from backend.utils.exceptions import error_response


async def db_transaction_wrapper(
    func: Callable, pool: Pool, global_transaction: bool = False
):
    """
    Transaction wrapper over the flow which guarantees the whole flow rollback in case of the
    exception occurred in any of the flow components.

    `read_only` parameter must be set to True if the request is read only, the transaction will not be started,
    committed or rolled back.
    """

    tx = None
    conn = None

    try:
        conn = await pool.acquire()
        if global_transaction:
            tx = conn.transaction()
            await tx.start()
            logger.debug(f'{tx} started')

        result = await func(conn)
    except Exception as exc:
        # build exception web response
        response = await error_response(exc)
        result = OutroProtocol(response=response, is_ready=True)
        logger.error(
            f'A step component raised an error {traceback.format_exc()}'
        )

        if global_transaction and tx:
            # rollback transaction
            await asyncio.shield(tx.rollback())
            logger.debug(f"{tx} rolled back")
    else:
        # commit transaction
        if global_transaction:
            logger.debug(f'{tx} is committed')
            await asyncio.shield(tx.commit())
    finally:
        if global_transaction and tx:
            logger.debug(f'Final transaction state: {tx._state}')

        if conn:
            await asyncio.shield(pool.release(conn))
            # Pool is now released

    return result
