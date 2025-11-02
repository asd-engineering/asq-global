"""
backend.tests.test_asyncpg
"""


import asyncio
import contextlib
import traceback

import pytest
from aiohttp.test_utils import make_mocked_request
from asyncpg import exceptions
from asyncpg.pool import PoolConnectionProxy

from backend.apps.base.protocols import IntroProtocol
from backend.apps.configuration.signals.listed import Listed
from backend.apps.configuration.stores.all_configurations import (
    AllConfigurations,
)
from backend.apps.database.stores import db_transaction_wrapper, DBConnector
from backend.reflow import Reflow
from backend.server_utils.setup_persistent_connection import (
    get_persistent_connection,
)


@pytest.mark.asyncio
class TestConnectionProtocol:
    async def test_query_rollback(self, db_protocol_rollback):
        conn = db_protocol_rollback.connection

        await conn.execute_b(
            """
            drop table if exists _rollback_test_;
            """
        )

        _temp_table_query = 'CREATE TABLE _rollback_test_ AS (select 1);'
        _count_query = "Select count(*) from _rollback_test_;"

        tr = conn.transaction()
        await tr.start()

        await conn.execute_b(_temp_table_query)
        _result = await conn.fetch_b(_count_query)

        # Within current transaction, table exist with 1 record
        assert _result[0]["count"] == 1

        # Execute rollback, do not commit
        await tr.rollback()

        # Catch error to prove table does not exist
        with contextlib.suppress(exceptions.UndefinedTableError):
            _result = await conn.fetch_b(_count_query)
        # Proves we do not commit after a rollback was initiated
        with contextlib.suppress(exceptions._base.InterfaceError):
            await tr.commit()


@pytest.mark.asyncio
class TestPersistentDatabaseConnection:
    async def test_persistent_database_connection(self, web_app):
        conn = web_app['PERSISTENT_DB_CONNECTION']

        await conn.execute_b(
            """
            drop table if exists _test_table_;
            """
        )

        # create temp db table
        await conn.execute_b(
            """
            create table _test_table_ as (select 1);
            """
        )

        assert (
            await conn.fetchval_b(
                """
            select count(1) from _test_table_;
            """
            )
            == 1
        )

        await conn.execute(
            """
            drop table if exists _test_table_;
            """
        )


@pytest.mark.asyncio
class TestGetPersistentConnection:
    async def test_get_persistent_connection(self, web_app):
        conn = await get_persistent_connection(web_app)
        assert conn == web_app['PERSISTENT_DB_CONNECTION']

        await web_app['PERSISTENT_DB_CONNECTION'].close()
        assert web_app['PERSISTENT_DB_CONNECTION'].is_closed()

        new_conn = await get_persistent_connection(web_app)
        assert new_conn == web_app['PERSISTENT_DB_CONNECTION']
        assert conn != new_conn


@pytest.mark.asyncio
class TestPoolConnectionsLeakOnClientDisconnection:
    async def test_connections_leak(self, web_app):
        request = make_mocked_request('GET', 'configuration/')
        request.app['pool'] = web_app['pool']

        async def _dummy_resource():
            try:
                intro = IntroProtocol(request)
                await db_transaction_wrapper(
                    func=lambda connection: self._configurations_listing_flow(
                        connection
                    ).resolved(intro),
                    pool=request.app['pool'],
                )
            except Exception:
                traceback.print_exc()

        for _ in range(150):  # try 150 times
            future = asyncio.ensure_future(_dummy_resource())
            await asyncio.sleep(
                0.09
            )  # this sleep allows to call pool connection
            future.cancel()

    @staticmethod
    def _configurations_listing_flow(
        connection: PoolConnectionProxy,
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'configurations': AllConfigurations(),
                    'db_connected': DBConnector(connection),
                    'listed': Listed(),
                }
            )
            .with_relations({'listed': {'configurations': 'db_connected'}})
        )
