"""
backend.tests.test_middleware
"""

import http
import json
import time

import jwt
import pytest
from aiohttp import web, web_exceptions
from aiohttp.test_utils import make_mocked_request
from tartiflette import TartifletteError

from backend.tests import conftest
from backend.main.middlewares import (
    request_handler,
    blacklist_handler,
    blacklisted_users_handler,
)
from backend.tests.conftest import settings
from backend.utils import exceptions
from backend.utils.blacklist import BlacklistState


@pytest.mark.asyncio
class TestAuthenticateMiddleware:
    @pytest.mark.parametrize(
        'test_case',
        [
            'not_authenticated',
            'authenticated',
            'incorrect_token',
            'bad_user_email',
            'no_cache_information',
        ],
    )
    async def test_middleware_adds_account(
        self,
        web_app,  # conftest fixture
        db_protocol_rollback,  # conftest fixture
        redis,  # conftest fixture
        test_case,
    ) -> None:
        conn = db_protocol_rollback.connection

        async def handler(req):
            account_ = req.get('account')
            response_data = {
                'account': account_.model_dump() if account_ else {}
            }
            return web.json_response(response_data, status=http.HTTPStatus.OK)

        # get random account ID and email
        account = await conn.fetchrow(
            """
            select account_id, email from account order by random() limit 1;
            """
        )
        assert account
        account_id = account['account_id']
        account_email = account['email']

        token_payload = {
            'id': account_id,
            'email': account_email,
            'timest': time.time(),
        }
        access_token = jwt.encode(token_payload, settings.ACCESS_TOKEN_KEY)

        headers = {}
        if test_case == 'authenticated':
            headers['Authorization'] = f'Bearer {access_token}'
        elif test_case == 'incorrect_token':
            token_payload = {
                'id': account_id + 1,
                'email': account_email,
                'timest': time.time(),
            }
            access_token = jwt.encode(token_payload, settings.ACCESS_TOKEN_KEY)
            headers['Authorization'] = f'Bearer {access_token}'
        elif test_case == 'bad_user_email':
            token_payload = {
                'id': account_id,
                'email': 'test@asq.global',
                'timest': time.time(),
            }
            access_token = jwt.encode(token_payload, settings.ACCESS_TOKEN_KEY)
            headers['Authorization'] = f'Bearer {access_token}'

        request = make_mocked_request(
            'GET',
            '/',
            headers=headers,
        )
        request.app['pool'] = web_app['pool']

        if test_case != 'no_cache_information':
            await redis.set(
                f'{conftest.settings.ACCESS_TOKEN_CACHE_PREFIX}:{access_token}',
                json.dumps({'id': account_id, 'email': account_email}),
            )
        request.app['redis'] = redis

        response = await request_handler(request, handler)
        assert response.status == http.HTTPStatus.OK

        json_response = json.loads(response.body)
        assert bool(json_response['account']) == (test_case == 'authenticated')

        if test_case == 'authenticated':
            assert json_response['account']['account_id'] == account_id
            assert json_response['account']['email'] == account_email


@pytest.mark.asyncio
class TestBlacklistHandlerMiddleware:
    @staticmethod
    def _get_headers(test_case):
        if test_case == 'has_blacklisted_user_agent':
            return {'User-Agent': 'Expanse'}
        elif test_case == 'has_blacklisted_ip_address':
            return {'X-Forwarded-For': '0.0.0.0'}
        return {}

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_request',
            'has_blacklisted_user_agent',
            'has_blacklisted_ip_address',
        ],
    )
    async def test_blacklist_handler(
        self,
        test_case,
    ):
        async def handler(*args, **kwargs):
            return web.json_response({}, status=http.HTTPStatus.OK)

        if test_case == 'has_blacklisted_user_agent':
            blacklist = BlacklistState()
            blacklist._ip_addresses.add('0.0.0.0')

        request = make_mocked_request(
            'GET',
            '/',
            headers=self._get_headers(test_case),
        )
        response = await blacklist_handler(request, handler)

        if test_case == 'valid_request':
            assert response.status == http.HTTPStatus.OK
        else:
            assert response.status == http.HTTPStatus.FORBIDDEN


@pytest.mark.asyncio
class TestBlacklistedUsersHandlerMiddleware:
    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_authenticated_request',
            'valid_not_authenticated_request',
            'has_blacklisted_email',
        ],
    )
    async def test_blacklisted_users_handler(
        self,
        test_case,
        account_protocol,  # conftest fixture
    ):
        async def handler(*args, **kwargs):
            return web.json_response({}, status=http.HTTPStatus.OK)

        if test_case == 'has_blacklisted_email':
            blacklist = BlacklistState()
            blacklist._emails.add(account_protocol.account.email)

        request = make_mocked_request(
            'GET',
            '/',
            headers={},
        )
        if test_case in (
            'valid_authenticated_request',
            'has_blacklisted_email',
        ):
            request['account'] = account_protocol.account
        response = await blacklisted_users_handler(request, handler)

        if test_case in (
            'valid_authenticated_request',
            'valid_not_authenticated_request',
        ):
            assert response.status == http.HTTPStatus.OK
        else:
            assert response.status == http.HTTPStatus.FORBIDDEN


@pytest.mark.asyncio
class TestErrorHandlerMiddleware:
    @pytest.mark.parametrize(
        'raised_exc_class',
        [
            # BaseError - ProcessingError
            exceptions.ProcessingError,
            # BaseError - ProcessingError
            exceptions.ApiAccessError,
            # web_exceptions.HTTPNotFound
            web_exceptions.HTTPNotFound,
            # ValueError
            ValueError,
            # Graphql error
            TartifletteError,
            # Any other unexpected error
            ZeroDivisionError,
        ],
    )
    async def test_request_handler_can_raise_errors(
        self,
        raised_exc_class,
    ) -> None:
        if raised_exc_class == web_exceptions.HTTPNotFound:
            error = raised_exc_class()
            expected_status_code = 404
            error_type = exceptions.ErrorTypes.GENERAL.value
            error_entity = 'router'
        elif raised_exc_class == ValueError:
            error = raised_exc_class()
            expected_status_code = 400
            error_type = exceptions.ErrorTypes.VALIDATION.value
            error_entity = 'component'
        elif raised_exc_class in [
            exceptions.ProcessingError,
            exceptions.ApiAccessError,
        ]:
            error = raised_exc_class(entity='test_entity')
            expected_status_code = error._status_code
            error_type = error._error_type.value
            error_entity = error._error['entity']
        else:
            error = raised_exc_class('exc message')
            expected_status_code = 500
            error_type = exceptions.ErrorTypes.SYSTEM.value
            error_entity = (
                'graphql' if raised_exc_class == TartifletteError else 'system'
            )

        async def handler(req):
            raise error

        request = make_mocked_request('GET', '/')

        middleware_response = await request_handler(request, handler)
        assert middleware_response.status == expected_status_code

        json_response = json.loads(middleware_response.text)
        assert json_response['uuid']
        assert json_response['status_code'] == expected_status_code
        assert json_response['error_type'] == error_type
        assert json_response['entity'] == error_entity
        assert json_response['text'] is not None
