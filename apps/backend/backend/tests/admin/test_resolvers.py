"""
backend.tests.admin.test_resolvers
"""

import pytest

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.database.resources.query_mixin import GQLReadingMixin


@pytest.mark.asyncio
class TestGetVendorTokensQuery(GQLReadingMixin):
    """
    Test for the `get_vendor_tokens` query
    """

    GQL_FILE_PATH = 'tests/admin/queries/get_vendor_tokens.gql'

    @staticmethod
    async def _get_vendor_id(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            vendor_id = await conn.fetchval(
                """
                select  aor.account_id
                from    account_organisation_role aor
                order by random()
                limit   1;
                """
            )
            assert vendor_id
        return vendor_id

    @staticmethod
    async def _get_admin_account(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                where   a.is_admin is true
                order by random()
                limit   1;
                """,
            )
            assert account
        account = AccountModel(**account)
        return account

    async def test_query_success(
        self, ttftt_engine, ttftt_engine_context, db_connected_protocol, redis
    ):
        admin = await self._get_admin_account(db_connected_protocol)
        vendor_id = await self._get_vendor_id(db_connected_protocol)

        req = ttftt_engine_context['req']
        req['account'] = admin
        ttftt_engine_context['req'] = req
        ttftt_engine_context['app']['redis'] = redis

        variables = {'account_id': vendor_id}

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables=variables,
        )

        # Check the result of query has been successfully retrieved
        assert result['data']['get_vendor_tokens']
        assert result['data']['get_vendor_tokens']['account_id'] == vendor_id
        assert result['data']['get_vendor_tokens']['access_token']
        assert result['data']['get_vendor_tokens']['refresh_token']


@pytest.mark.asyncio
class TestGetCustomerTokensQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/admin/queries/get_customer_tokens.gql'

    @staticmethod
    async def _get_customer_id(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            customer_id = await conn.fetchval(
                """
                select  a.account_id
                from    account a
                left join account_organisation_role aor on a.account_id = aor.account_id
                where   aor.account_id is null
                and     a.account_state = 'BOOKER'::accountstates
                order by random()
                limit   1;
                """
            )
            assert customer_id
        return customer_id

    @staticmethod
    async def _get_admin_account(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                where   a.is_admin is true
                order by random()
                limit   1;
                """,
            )
            assert account
        account = AccountModel(**account)
        return account

    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
        redis,  # conftest fixture
    ):
        admin = await self._get_admin_account(db_connected_protocol)
        customer_id = await self._get_customer_id(db_connected_protocol)

        req = ttftt_engine_context['req']
        req['account'] = admin
        ttftt_engine_context['req'] = req
        ttftt_engine_context['app']['redis'] = redis

        variables = {'account_id': customer_id}

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
            variables=variables,
        )

        # Check the result of query has been successfully retrieved
        assert result['data']['get_customer_tokens']
        assert (
            result['data']['get_customer_tokens']['account_id'] == customer_id
        )
        assert result['data']['get_customer_tokens']['access_token']
        assert result['data']['get_customer_tokens']['refresh_token']


@pytest.mark.asyncio
class TestAllPayoutsQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/admin/queries/get_all_payouts.gql'

    @staticmethod
    async def _get_admin_account(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                where   a.is_admin is true
                order by random()
                limit   1;
                """,
            )
            assert account
        account = AccountModel(**account)
        return account

    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        admin = await self._get_admin_account(db_connected_protocol)

        req = ttftt_engine_context['req']
        req['account'] = admin
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )

        # Check the result of query has been successfully retrieved
        assert result['data']['all_payouts'] is not None


@pytest.mark.asyncio
class TestAllVendorsQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/admin/queries/get_all_vendors.gql'

    @staticmethod
    async def _get_admin_account(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                where   a.is_admin is true
                order by random()
                limit   1;
                """,
            )
            assert account
        account = AccountModel(**account)
        return account

    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        admin = await self._get_admin_account(db_connected_protocol)

        req = ttftt_engine_context['req']
        req['account'] = admin
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )

        # Check the result of query has been successfully retrieved
        assert result['data']['get_vendors'] is not None

        for vendor in result['data']['get_vendors']:
            assert vendor.get('organisation_id')
            assert vendor.get('organisation_name')


@pytest.mark.asyncio
class TestAllCustomersQuery(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/admin/queries/get_all_customers.gql'

    @staticmethod
    async def _get_admin_account(db_connected_protocol):
        async with db_connected_protocol.connection.acquire() as conn:
            account = await conn.fetchrow(
                """
                select  a.*
                from    account a
                where   a.is_admin is true
                order by random()
                limit   1;
                """,
            )
            assert account
        account = AccountModel(**account)
        return account

    async def test_query_success(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        db_connected_protocol,  # conftest fixture
    ):
        admin = await self._get_admin_account(db_connected_protocol)

        req = ttftt_engine_context['req']
        req['account'] = admin
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )

        # Check the result of query has been successfully retrieved
        assert result['data']['get_customers'] is not None

        for customer in result['data']['get_customers']:
            assert not customer.get('organisation_id')
            assert not customer.get('organisation_name')
            assert customer.get('account_state') == UserRoleStates.BOOKER.value
