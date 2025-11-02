"""
backend.tests.account.test_mixins
"""
import datetime
import enum
import json
import time

import pytest
from asyncio import sleep

from backend.apps.account.mixins.account_mixin import AccountMixin
from backend.main import settings
from backend.tests.conftest import not_raises
from backend.utils.exceptions import TooManyRequestsError


class AccountMixinTestCase(enum.Enum):
    HAS_NO_REDIS_CACHE_STORED = enum.auto()
    HAS_CACHE_BUT_NO_LAST_SEND = enum.auto()
    HAS_CACHE_BUT_NO_SEND_TIMEST = enum.auto()
    HAS_CACHE_BUT_DELAY_VALUE_VIOLATED = enum.auto()
    HAS_CACHE_ALL_SUCCESS = enum.auto()


@pytest.mark.asyncio
class TestAccountMixin:
    func_value = None

    @pytest.mark.parametrize('is_key_expired', [False, True])
    async def test_generate_and_cache_phone_code(
        self, mocked_aiohttp_request, is_key_expired
    ):
        cache = mocked_aiohttp_request.app['redis']

        mixin = AccountMixin()

        data_to_store_in_cache = {
            'id': 1,
            'user_name': 'Test User',
            'locale': 'EN',
        }
        key_expires_in = 1 if is_key_expired else settings.AUTH_TOKEN_LIFETIME

        phone_code = await mixin.generate_and_cache_phone_code(
            cache=cache, expire=key_expires_in, **data_to_store_in_cache
        )

        # check the data was successfully stored in Redis
        key = mixin._phone_code_key(phone_code)
        json_cached_data = await cache.get(key)
        cached_data = json.loads(json_cached_data)

        assert cached_data['id'] == data_to_store_in_cache['id']
        assert cached_data['user_name'] == data_to_store_in_cache['user_name']
        assert cached_data['locale'] == data_to_store_in_cache['locale']

        # check the key expiration
        # assert bool(await cache.ttl(key)) != is_key_expired  # doesn't work with fakeredis

    @pytest.mark.parametrize('is_key_expired', [False, True])
    async def test_cache(self, is_key_expired, mocked_aiohttp_request):
        cache = mocked_aiohttp_request.app['redis']

        mixin = AccountMixin()

        data_to_store_in_cache = {
            'id': 1,
            'user_name': 'Test User',
            'locale': 'EN',
        }
        key_expires_in = 1 if is_key_expired else settings.AUTH_TOKEN_LIFETIME

        key = 'test_key'
        await mixin.cache(
            cache=cache,
            key=key,
            expire=key_expires_in,
            **data_to_store_in_cache,
        )

        # check the data was successfully stored in Redis
        json_cached_data = await cache.get(key)
        cached_data = json.loads(json_cached_data)

        assert cached_data['id'] == data_to_store_in_cache['id']
        assert cached_data['user_name'] == data_to_store_in_cache['user_name']
        assert cached_data['locale'] == data_to_store_in_cache['locale']
        assert cached_data['last_send']
        assert cached_data['send_timest']

        # check the key expiration
        # assert bool(await cache.ttl(key)) != is_key_expired  # doesn't work with fakeredis

    async def test_phone_code_key(self):
        mixin = AccountMixin()

        code = '1234'

        key = mixin._phone_code_key(code)
        assert isinstance(key, str)
        assert key == f'phone_code:{code}'

    async def test_refresh_token_key(self):
        mixin = AccountMixin()

        token = '1234567890'

        key = mixin._refresh_token_key(token)
        assert isinstance(key, str)
        assert key == f'refresh_token:{token}'

    async def test_access_token_key(self):
        mixin = AccountMixin()

        token = '1234567890'

        key = mixin._access_token_key(token)
        assert isinstance(key, str)
        assert key == f'{settings.ACCESS_TOKEN_CACHE_PREFIX}:{token}'

    @pytest.mark.parametrize(
        'verification_method,value',
        [('phone', '+380500500505'), ('email', 'test@asq.global')],
    )
    async def test_verification_cache_key(self, verification_method, value):
        mixin = AccountMixin()

        key = mixin.verification_cache_key(
            method=verification_method, value=value
        )
        assert isinstance(key, str)
        assert key == f'verification_request:{verification_method}:{value}'

    @pytest.mark.parametrize('has_request', [False, True])
    async def test_delete_access_tokens(
        self, has_request, mocked_aiohttp_request
    ):
        cache = mocked_aiohttp_request.app['redis']

        mixin = AccountMixin()
        request = mocked_aiohttp_request if has_request else None
        access_token = refresh_token = 'slgjhaugoauglgjlgal'

        # set access and refresh tokens to Redis
        access_token_key = mixin._access_token_key(token=access_token)
        refresh_token_key = mixin._refresh_token_key(token=refresh_token)
        await cache.set(access_token_key, access_token)
        await cache.set(refresh_token_key, refresh_token)

        assert await cache.get(access_token_key)
        assert await cache.get(refresh_token_key)

        # delete tokens from Redis
        await mixin._delete_access_tokens(
            cache=cache,
            access_token=access_token,
            refresh_token=refresh_token,
            request=request,
        )

        # check the tokens are removed from Redis
        if has_request:
            await sleep(
                2
            )  # switch the context to let the spawn task be finished

        assert not await cache.get(access_token_key)
        assert not await cache.get(refresh_token_key)

    async def test_account_with_tokens(self, mocked_aiohttp_request):
        cache = mocked_aiohttp_request.app['redis']

        mixin = AccountMixin()
        test_account = {'account_id': 1, 'email': 'test@asq.global'}

        updated_account = await mixin._account_with_tokens(
            cache=cache, account=test_account, request=mocked_aiohttp_request
        )
        assert updated_account['access_token']
        assert updated_account['refresh_token']

        await sleep(2)  # switch the context to let the spawn task be finished

        # check the tokens are saved to the cache
        assert await cache.get(
            mixin._access_token_key(updated_account['access_token'])
        )
        assert await cache.get(
            mixin._refresh_token_key(updated_account['refresh_token'])
        )

    async def test_run_and_cache(self, mocked_aiohttp_request):
        cache = mocked_aiohttp_request.app['redis']

        mixin = AccountMixin()

        redis_key = 'test_key'
        test_data = {'id': 1}

        async def _inner_func(*args, **kwargs):
            self.func_value = kwargs['id']

        await mixin.run_and_cache(
            cache=cache,
            key=redis_key,
            func=_inner_func,
            **test_data,
        )

        # check the test data was set to Redis
        json_redis_data = await cache.get(redis_key)
        redis_data = json.loads(json_redis_data)
        assert redis_data['id'] == 1
        assert redis_data['last_send']
        assert redis_data['send_timest']

        # check the inner function was called and executed
        assert self.func_value == 1

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            (
                AccountMixinTestCase.HAS_NO_REDIS_CACHE_STORED,
                not_raises(Exception),
            ),
            (
                AccountMixinTestCase.HAS_CACHE_BUT_NO_LAST_SEND,
                not_raises(Exception),
            ),
            (
                AccountMixinTestCase.HAS_CACHE_BUT_NO_SEND_TIMEST,
                not_raises(Exception),
            ),
            (
                AccountMixinTestCase.HAS_CACHE_BUT_DELAY_VALUE_VIOLATED,
                pytest.raises(TooManyRequestsError),
            ),
            (
                AccountMixinTestCase.HAS_CACHE_ALL_SUCCESS,
                not_raises(Exception),
            ),
        ],
    )
    async def test_retry_cached(
        self,
        test_case,
        expected_error,
        mocked_aiohttp_request,
    ):
        cache = mocked_aiohttp_request.app['redis']

        mixin = AccountMixin()

        redis_key = 'test_key'
        test_data = {'id': 2}
        delay = settings.RESEND_AUTH_TOKEN_DELAY
        last_send = send_timest = time.time()

        if test_case in (
            AccountMixinTestCase.HAS_CACHE_BUT_DELAY_VALUE_VIOLATED,
            AccountMixinTestCase.HAS_CACHE_ALL_SUCCESS,
        ):
            test_data['last_send'] = last_send
            test_data['send_timest'] = send_timest

        if test_case == AccountMixinTestCase.HAS_CACHE_ALL_SUCCESS:
            delay = 0.000000001

        async def _inner_func(*args, **kwargs):
            self.func_value = kwargs['id']

        if test_case != AccountMixinTestCase.HAS_NO_REDIS_CACHE_STORED:
            # save test data to cache
            await cache.set(redis_key, json.dumps(test_data))

        with expected_error:
            cache_data = await mixin.retry_cached(
                cache=cache,
                key=redis_key,
                func=_inner_func,
                delay=delay,
                request=mocked_aiohttp_request,
            )

            if test_case in (
                AccountMixinTestCase.HAS_NO_REDIS_CACHE_STORED,
                AccountMixinTestCase.HAS_CACHE_BUT_NO_LAST_SEND,
                AccountMixinTestCase.HAS_CACHE_BUT_NO_SEND_TIMEST,
            ):
                assert cache_data is None
            else:
                assert cache_data
                assert cache_data['id'] == 2
                assert cache_data['last_send'] > last_send

                # check the inner function was called and executed
                assert self.func_value == 2

    @pytest.mark.parametrize(
        'test_case',
        [
            'all_valid',
            'no_account_id',
            'no_token',
        ],
    )
    async def test_cache_generated_email_token(
        self, mocked_aiohttp_request, test_case
    ):
        cache = mocked_aiohttp_request.app['redis']
        account_id = 1 if test_case != 'no_account_id' else None
        token = '123456789' if test_case != 'no_token' else None

        mixin = AccountMixin()

        await mixin._cache_generated_email_token(
            cache=cache, account_id=account_id, token=token
        )

        # check the token is saved to the cache
        cached_account_details = await cache.get(f'email_token:{token}')

        if test_case == 'all_valid':
            assert cached_account_details
            account_details = json.loads(cached_account_details)
            assert account_details['account_id'] == account_id
        else:
            assert not cached_account_details

    async def test_generate_email_token(self, mocked_aiohttp_request):
        cache = mocked_aiohttp_request.app['redis']
        account_id = 1

        mixin = AccountMixin()

        token = await mixin.generate_email_token(
            cache=cache, account_id=account_id
        )
        assert token

        # check the token is saved to the cache
        cached_account_details = await cache.get(f'email_token:{token}')
        assert cached_account_details

    async def test_send_welcome_email(self, mocked_aiohttp_request):
        cache = mocked_aiohttp_request.app['redis']
        account = {
            'account_id': 1,
            'email': 'test@asq.global',
            'first_name': 'John',
            'locale': 'NL',
        }

        mixin = AccountMixin()

        await mixin.send_welcome_email(
            account=account,
            request=mocked_aiohttp_request,
            email=account.get('email'),
            cache=cache,
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'user_creation_date_is_below_the_permission',
            'user_creation_date_is_over_the_permission',
        ],
    )
    async def test_has_user_event_permission(self, test_case):
        mixin = AccountMixin()

        if test_case == 'user_creation_date_is_below_the_permission':
            date = f'{(datetime.datetime.now() + datetime.timedelta(hours=1)):%Y-%m-%d %H:%M}'
        elif test_case == 'user_creation_date_is_over_the_permission':
            date = f'{(datetime.datetime.now() - datetime.timedelta(hours=1)):%Y-%m-%d %H:%M}'
        else:
            date = None

        has_permission = mixin.has_user_event_permission(date=date)

        if test_case == 'user_creation_date_is_below_the_permission':
            assert has_permission
        else:
            assert not has_permission
