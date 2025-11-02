"""
backend.apps.database.stores.db_connected
"""

import json
from typing import Optional, Union

import asyncio
from asyncpg.pool import PoolConnectionProxy
from buildpg import asyncpg
from asyncpg.exceptions._base import InterfaceError
from asyncpg.transaction import Transaction
from asyncpg.transaction import TransactionState
from buildpg.asyncpg import BuildPgConnection, BuildPgPool

from backend.apps.database import pool
from backend.apps.database.stores import DBConnectedProtocol
from backend.main import logger
from backend.main.settings import get_postgres_url
from backend.main.settings import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class DBConnected(Flowable):
    """
    ( DBConnected ) -> DBConnectedProtocol
    """

    # States
    _connection_dns: str
    _connection: Union[
        BuildPgPool, PoolConnectionProxy, BuildPgConnection
    ] = None
    _transaction: Optional[Transaction] = None

    def __init__(self, connection_dns: str = '') -> None:
        """
        Initialization
        """

        super().__init__()

        self._connection_dns = connection_dns
        if not connection_dns and settings is not None:
            self._connection_dns = get_postgres_url(settings)

    def __del__(self) -> None:
        """
        De-initialization of the class instance.
        """

        logger.debug('-- DBConnector.__del__ completed --')

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return True

    async def output(self) -> DBConnectedProtocol:
        """
        Producing typed output for other step-components
        """

        await self._setup_pool()
        await self._setup_connection()
        await self._setup_transaction()
        await self._start_transaction()

        return DBConnectedProtocol(connection=self._connection)

    @staticmethod
    async def _init_connection(connection: PoolConnectionProxy):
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

    async def _setup_pool(self):
        """
        Connections pool setup.
        """

        if pool.pool is None:
            try:
                # ToDo: Bring pool variables to a higher level.
                # (need min_size=5 for unit_test)
                pool.pool = await asyncpg.create_pool_b(
                    self._connection_dns,
                    min_size=5,
                    loop=asyncio.get_event_loop(),
                    init=self._init_connection,
                )
            except Exception as exc:
                raise exceptions.DBConnectingError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                    error_meta={'connection_dns': self._connection_dns},
                ) from exc

    async def _setup_connection(self):
        """
        Connection setup.
        """

        if self._connection is None:
            try:
                _connection = await pool.pool.acquire()
            except Exception as exc:
                raise exceptions.DBConnectingError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                    error_meta={'connection_dns': self._connection_dns},
                ) from exc
            else:
                self._connection = _connection

    async def _setup_transaction(self):
        """
        Transaction setup.
        """

        if self._transaction is None:
            try:
                self._transaction = self._connection.transaction()
            except Exception as exc:
                raise exceptions.DBConnectingError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                    error_meta={'connection_dns': self._connection_dns},
                ) from exc

    async def _start_transaction(self):
        """
        Start new transaction.
        """

        if (
            self._transaction is not None
            and self._transaction._state is not TransactionState.STARTED
        ):
            try:
                await self._transaction.start()
            except InterfaceError as exc:
                logger.warning(exc)
            except Exception as exc:
                raise exceptions.DBConnectingError(
                    error_type=exceptions.ErrorTypes.SYSTEM,
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                    error_meta={'connection_dns': self._connection_dns},
                ) from exc
