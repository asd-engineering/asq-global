"""
backend.server
"""

import copy
import os
import sys

from backend.server_utils.setup_app_version import setup_version_info
from backend.server_utils.setup_background_tasks import (
    setup_background_tasks,
    destroy_background_tasks,
)
from backend.server_utils.setup_blacklist import setup_blacklist
from backend.server_utils.setup_cors import setup_cors
from backend.server_utils.setup_global_pool import setup_global_pool
from backend.server_utils.setup_graphql_engine import setup_graphql_engine
from backend.server_utils.setup_nats import setup_nats, destroy_nats
from backend.server_utils.setup_persistent_connection import (
    setup_persistent_connection,
    close_persistent_connection,
)
from backend.server_utils.setup_redis import setup_redis, destroy_redis
from backend.server_utils.setup_scheduler import (
    setup_scheduler,
    destroy_scheduler,
)
from backend.server_utils.setup_subscription_state import (
    setup_subscription_state,
)
from backend.server_utils.setup_swagger import (
    setup_swagger,
    destroy_mock_server,
)
from backend.server_utils.setup_websockets import (
    setup_websockets,
    close_websockets,
)
from backend.server_utils.setup_x_forwarded import setup_x_forwarded

if __name__ == '__main__':
    # Need this if we do not use `adev runserver` but want to start with
    # pipenv run python backend/server.py
    sys.path.append(
        os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    )

import pprint
from typing import List, Optional

import uvloop
from aiohttp import web
from aiohttp.web_exceptions import HTTPTemporaryRedirect

from backend.main import logger, middlewares, routes, settings


# Aiohttp web & Sentry analytics
if 'pytest' not in sys.modules:
    import sentry_sdk
    from sentry_sdk.integrations.aiohttp import AioHttpIntegration

    sentry_sdk.init(  # type: ignore
        dsn=str(settings.SENTRY_DSN), integrations=[AioHttpIntegration()]
    )

# Connection error with UVLOOP: [Errno 111] Connection refused
# Connection error without UVLOOP: [Errno 111] Connect call failed ('127.0.0.1', 5432)
uvloop.install()


async def prepare_app(app: web.Application) -> None:
    """
    Prepare application for start:
    - add routing paths
    - setup cache connection
    - setup database connection
    - setup ZMQ sockets
    - generate Swagger documentation
    - fire development mock server (only if DEBUG=True)
    - setup CORS policy
    - setup Global GraphQL subscriptions state singleton
    """

    routes.setup_routes(app)
    await setup_scheduler(app=app)
    setup_redis(app=app)
    setup_websockets(app=app)
    await setup_nats(app=app)
    setup_version_info(app=app)
    await setup_swagger(app=app)
    await setup_blacklist(app=app)
    await setup_subscription_state(app=app)
    await setup_cors(app=app)
    await setup_x_forwarded(app=app)


async def on_cleanup(app: web.Application) -> None:
    """
    On application stop:
    - close Redis connections
    - close all opened sockets
    - release persistent DB connection
    """

    logger.info('Cleaning up webserver')

    await destroy_redis(app=app)
    await destroy_nats(app=app)
    await close_persistent_connection(app=app)


async def on_shutdown(app: web.Application) -> None:
    """
    On server shutdown close sockets and stop mock server.
    """

    logger.info('Shutting down webserver')

    await close_websockets(app=app)
    await destroy_mock_server()
    await destroy_scheduler(app=app)


def init_app(config: Optional[List[str]] = None) -> web.Application:
    """
    Aiohttp application initialization.
    """

    if settings.ENVIRONMENT == 'verhuur' and any(
        [
            settings.MOCK_GOOGLE_MAPS_CLIENT_AUTOCOMPLETE_RESPONSE,
            settings.MOCK_GOOGLE_MAPS_CLIENT_PLACE_RESPONSE,
            settings.MOCK_GOOGLE_MAPS_CLIENT_FIND_PLACE_RESPONSE,
            settings.MOCK_IMAGEKIT,
            settings.CHAT_DISABLED,
            settings.MOCK_KVK_SUGGEST,
            settings.CRONOFY_DISABLED,
            settings.MOCK_ZAPIER_RESPONSE,
        ]
    ):
        logger.critical(
            f'Please, disable all mocks for ENVIRONMENT {settings.ENVIRONMENT} in the settings'
        )
        exit(1)

    app = web.Application(
        middlewares=[
            web.normalize_path_middleware(
                redirect_class=HTTPTemporaryRedirect
            ),
            middlewares.blacklist_handler,
            middlewares.request_handler,
            middlewares.blacklisted_users_handler,
            middlewares.response_handler,
        ],
        client_max_size=int(
            str(settings.IMAGE_MAX_SIZE)
        ),  # Fix: for file upload; ToDo:  move to route level!
    )
    app['settings'] = settings  # project settings

    # Show final settings in terminal (sensitive data is hidden)
    pp = pprint.PrettyPrinter(indent=4)
    settings_dict_copy = copy.deepcopy(settings.__dict__)
    settings_dict = {
        key: f'**********{value[-5:]}'
        if key.endswith('KEY')
        or key.endswith('TOKEN')
        or key.endswith('SECRET')
        else value
        for key, value in settings_dict_copy.items()
        if not key.startswith('_')
    }
    settings_dict['DATABASE'][
        'database'
    ] = f'**********{settings_dict["DATABASE"]["database"][-3:]}'
    settings_dict['DATABASE'][
        'password'
    ] = f'**********{settings_dict["DATABASE"]["password"][-3:]}'
    settings_dict['DATABASE'][
        'user'
    ] = f'**********{settings_dict["DATABASE"]["user"][-3:]}'
    pp.pprint(settings_dict)

    db_args = app['settings'].DATABASE

    logger.debug(f'Connecting with database using {db_args}')

    # Hooks
    app.cleanup_ctx.append(setup_global_pool)
    app.cleanup_ctx.append(setup_persistent_connection)
    app.on_startup.append(prepare_app)
    app.on_startup.append(setup_background_tasks)
    app.on_cleanup.append(on_cleanup)
    app.on_cleanup.append(destroy_background_tasks)
    app.on_shutdown.append(on_shutdown)

    setup_graphql_engine(app=app)
    return app


def create_app() -> web.Application:
    """
    Create application instance.
    """

    return init_app()


def main() -> None:
    """
    Server entry point.
    """

    app = init_app()

    web.run_app(
        app,
        host=app['settings'].BACKEND_HOST,
        port=app['settings'].BACKEND_PORT,
    )


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        logger.critical(exc)
