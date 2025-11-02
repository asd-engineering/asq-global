"""
backend.tests.account.test_mutations
"""

import json

import pytest

from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.apps.account.types import UserRoleStates
from backend.apps.database.resources.query_mixin import GQLReadingMixin


TEST_EMAIL_TOKEN = 'asdfghjkl'


@pytest.mark.asyncio
class TestGetAccessTokensMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/account/queries/get_access_tokens.gql'

    @pytest.mark.parametrize('has_response', [True, False])
    async def test_get_access_tokens_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        account_protocol,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
        has_response,
        db_protocol_rollback,  # conftest fixture
    ):
        cache = mocked_aiohttp_request.app['redis']

        conn = db_protocol_rollback.connection
        account_id = account_protocol.account.account_id
        ttftt_engine_context['req'] = mocked_aiohttp_request
        ttftt_engine_context['app'] = mocked_aiohttp_request.app

        # set cache
        if has_response:
            await cache.set(
                f'email_token:{TEST_EMAIL_TOKEN}',
                json.dumps({'account_id': account_id}),
            )

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'email_token': TEST_EMAIL_TOKEN},
            context=ttftt_engine_context,
        )

        if has_response:
            assert result['data']['get_access_tokens']
            account = result['data']['get_access_tokens']

            assert account['account_id'] == account_id
            assert account['access_token']
            assert account['refresh_token']

            # check the `ts_last_seen` column was successfully updated
            assert await conn.fetchval(
                """
                select ts_last_seen from account where account_id = $1;
                """,
                account_id,
            )
        else:
            assert not result['data']['get_access_tokens']


@pytest.mark.asyncio
class TestSwitchUserRoleStateMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/account/queries/switch_user_role_state.gql'

    @pytest.mark.parametrize(
        'role_state',
        [
            UserRoleStates.VENDOR,
            UserRoleStates.BOOKER,
        ],
    )
    async def test_switch_user_role_state_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        account_protocol,  # conftest fixture
        role_state,
    ):
        # set request account
        account = account_protocol.account
        req = ttftt_engine_context['req']
        req['account'] = account
        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            variables={'role_state': role_state},
            context=ttftt_engine_context,
        )

        assert result['data']['switch_user_role_state']
        account = result['data']['switch_user_role_state']

        assert account['account_id'] == account_protocol.account.account_id
        assert account['account_state'] == role_state


@pytest.mark.asyncio
class TestDeleteAccountMutation(GQLReadingMixin):
    GQL_FILE_PATH = 'tests/account/queries/delete_account.gql'

    @pytest.mark.parametrize(
        'is_authenticated',
        [True, False],
    )
    async def test_delete_account_mutation(
        self,
        ttftt_engine,  # conftest fixture
        ttftt_engine_context,  # conftest fixture
        account_protocol,  # conftest fixture
        is_authenticated,
    ):
        req = ttftt_engine_context['req']
        account = account_protocol.account
        if is_authenticated:
            cache = req.app['redis']
            mixin = AccountMixin()
            account_with_tokens = await mixin._account_with_tokens(
                cache=cache, account=account.model_dump(), request=req
            )
            req['account'] = account
            req['access_token'] = account_with_tokens.get('access_token')

        ttftt_engine_context['req'] = req

        result = await ttftt_engine.execute(
            self._read_gql(),
            context=ttftt_engine_context,
        )
        assert (
            result['data']['delete_account']
            if is_authenticated
            else result['errors']
        )
