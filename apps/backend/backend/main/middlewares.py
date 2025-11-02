"""
backend.main.middlewares
"""

import http
import json
from concurrent.futures._base import CancelledError
from contextlib import asynccontextmanager
from typing import Any, Dict, Callable, AsyncGenerator, Optional

import jwt
from aiohttp import web
from aiohttp.web_middlewares import middleware
from buildpg import V

from backend.apps.account.models import AccountModel
from backend.apps.base.mixins.cache_mixin import CacheMixin
from backend.apps.category.resources.listing import Listing as CategoryListing
from backend.apps.category.views import CategoryViewSet
from backend.apps.configuration.resources.listing import (
    Listing as ConfigurationListing,
)
from backend.apps.configuration.views import ConfigurationViewSet
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.feature.resources.listing import Listing as FeatureListing
from backend.apps.feature.views import FeatureViewSet
from backend.main import settings, logger
from backend.utils.blacklist import BlacklistState
from backend.utils.exceptions import error_response
from backend.utils.graphql_request_context import GraphQLRequestContext


@middleware
async def response_handler(
    request: web.Request, handler: Callable
) -> web.Response:
    """
    Middleware for handling responses.
    Adds additional headers to the response:
    Content-Security-Policy - to prevent clickjacking;
    Strict-Transport-Security - to force HTTPS;
    X-Powered-By - to hide the server information;
    X-Content-Type-Options - to prevent MIME sniffing;
    """

    try:
        response: web.Response = await handler(request)
        response.headers[
            'Content-Security-Policy'
        ] = "frame-ancestors 'self' https://*.storyblok.com;"
        response.headers[
            'Strict-Transport-Security'
        ] = 'max-age=31536000; includeSubDomains'
        response.headers['X-Powered-By'] = 'Python'
        response.headers['X-Content-Type-Options'] = 'nosniff'
    except Exception as exc:
        logger.warning(
            'Exception raised in a middleware trying to handle response'
        )
        logger.warning(str(exc))
        return await error_response(exc)
    else:
        return response


@middleware
async def blacklist_handler(
    request: web.Request, handler: Callable
) -> web.Response:
    """
    Block incoming requests which are blacklisted.

    Blacklist:
    - IP addresses
    - User agents

    IP blacklist is stored in the Blacklist singleton in the memory.
    """

    blacklist = BlacklistState()

    if 'Expanse' in request.headers.get('User-Agent', ''):
        logger.warning(
            f'Request blocked by the blacklist middleware. User-Agent: {request.headers.get("User-Agent", "")}'
        )
        return web.Response(status=http.HTTPStatus.FORBIDDEN)

    user_ip_address = request.headers.get('X-Forwarded-For')
    logger.info(f'User IP is: {user_ip_address}')

    if user_ip_address in blacklist.ip_addresses:
        logger.warning(
            f'Request blocked by the blacklist middleware. IP address: {user_ip_address}'
        )
        return web.Response(status=http.HTTPStatus.FORBIDDEN)

    response: web.Response = await handler(request)

    return response


API_CACHE_SET = {
    f'/api/{CategoryViewSet.prefix_api_path}{CategoryListing.list_categories.path}',
    f'/api/{ConfigurationViewSet.prefix_api_path}{ConfigurationListing.list_configurations.path}',
    f'/api/{FeatureViewSet.prefix_api_path}{FeatureListing.list_global_features.path}',
    f'/api/{FeatureViewSet.prefix_api_path}{FeatureListing.list_space_features.path}',
    f'/api/{FeatureViewSet.prefix_api_path}{FeatureListing.list_venue_features.path}',
}


@middleware
async def request_handler(
    request: web.Request, handler: Callable
) -> web.Response:
    """
    Main middleware where the user get authenticated and the request starts to be handled.
    """

    is_websocket_request = str(request.rel_url) in {
        '/graphql_ws/',
        '/ws/',
    }  # TODO: Move to settings
    can_be_cached = (
        not is_websocket_request
        and request.method == 'GET'
        and str(request.rel_url) in API_CACHE_SET
    )
    cache_key = str(request.rel_url)
    caching_mixin = CacheMixin()

    if can_be_cached:
        cached_result = await caching_mixin.get_cached_result(
            cache=request.app['redis'], key=cache_key
        )
        if cached_result:
            return web.json_response(cached_result)

    if not is_websocket_request:
        # add account object for all endpoints except websockets
        try:
            request = await add_account_to_request(request)
        except CancelledError as exc:
            logger.warning(str(exc))
            # On client disconnection just return empty 200 OK
            return web.json_response({}, status=http.HTTPStatus.OK)
        except Exception as exc:
            logger.error(
                'Request handler middleware raised an error in user authentication:'
            )
            logger.error(str(exc))
            return await error_response(exc)

    try:
        response: web.Response = await handler(request)

        if (
            can_be_cached
            and response.body is not None
            and isinstance(response.body, bytes)
        ):
            ttl = 172_800
            await caching_mixin.cache_result(
                cache=request.app['redis'],
                key=cache_key,
                target=json.loads(response.body),
                ttl=ttl,
            )

        return response
    except CancelledError:
        # On client disconnection just return empty 200 OK
        return web.json_response({}, status=http.HTTPStatus.OK)
    except Exception as exc:
        logger.error(
            'Request handler middleware raised an error in the main handler:'
        )
        logger.error(str(exc))
        return await error_response(exc)


async def add_account_to_request(request: web.Request) -> web.Request:
    """
    Extract authorization token from the request headers. Must be a valid JWT token with `Bearer` prefix.
    Decoded token must contain account ID and account email.
    If there is a matching account record in the database then set the account model to the request storage.
    """

    authorization = request.headers.get('Authorization')
    request['account'] = None

    if authorization:
        token = authorization.split(' ')[-1]
        key = f'{settings.ACCESS_TOKEN_CACHE_PREFIX}:{token}'
        cached_account = await request.app['redis'].get(key)

        if cached_account:
            payload = jwt.decode(
                token, str(settings.ACCESS_TOKEN_KEY), algorithms=['HS256']
            )
            account_id = payload.get('id')
            account_email = payload.get('email')

            query_mixin = SQLReadingMixin()
            query_mixin.SQL_FILE_PATH = (
                'apps/account/queries/specific_account.sql'
            )
            where = (V('a.account_id') == account_id) & (
                V('a.email') == account_email
            )

            try:
                async with request.app['pool'].acquire() as conn:
                    account = await conn.fetchrow_b(
                        query_mixin._query, where=where
                    )
            except Exception as exc:
                logger.warning(
                    'Exception raised in a middleware trying to add account to request'
                )
                logger.warning(str(exc))
            else:
                request['account'] = (
                    AccountModel(**account) if account else None
                )

            request['access_token'] = token

    return request


@middleware
async def blacklisted_users_handler(
    request: web.Request, handler: Callable
) -> web.Response:
    """
    Block certain users based on the email address.
    Email blacklist is stored in the Blacklist singleton in the memory.
    """

    account: Optional[AccountModel] = request.get('account')
    if not account:
        _response: web.Response = await handler(request)
        return _response

    email = account.email
    blacklist = BlacklistState()
    if email in blacklist.emails:
        logger.warning(
            f'Request blocked by the blacklisted users middleware. Email: {email}'
        )
        return web.Response(status=http.HTTPStatus.FORBIDDEN)

    response: web.Response = await handler(request)
    return response


@asynccontextmanager
async def graphql_context_factory(
    context: Dict[str, Any], req: web.Request
) -> AsyncGenerator:
    """
    GraphQL middleware. Generates a context for each request.
    """

    request = await add_account_to_request(req)
    context_output = context.copy()
    ctx = GraphQLRequestContext(context_output)
    ctx.is_chain_valid = True
    ctx.chain = []
    ctx.req = request
    yield ctx
