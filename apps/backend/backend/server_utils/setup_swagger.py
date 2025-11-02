"""
backend.server_utils.setup_swagger
"""

import os

from aiohttp import web
from aiohttp_swagger3 import (
    SwaggerDocs,
    SwaggerUiSettings,
    RapiDocUiSettings,
    ReDocUiSettings,
)

from backend.main import settings
from backend.utils.requests_mocks import MockServer


async def setup_swagger(app: web.Application) -> None:
    """
    Setup Swagger endpoint for dev environment and start mock server.
    """

    if settings.DEBUG:
        if os.getenv('ENVIRONMENT', 'local'):
            SwaggerDocs(
                app,
                swagger_ui_settings=SwaggerUiSettings(path='/docs/'),
                redoc_ui_settings=ReDocUiSettings(path='/redoc'),
                rapidoc_ui_settings=RapiDocUiSettings(path='/rapidoc'),
                components=settings.SWAGGER_YAML_PATH,  # type: ignore
            )

        # Start local mock server
        await MockServer().init()


async def destroy_mock_server() -> None:
    """
    Destroy mock server.
    """

    if settings.DEBUG:
        # Shutdown local mock server
        await MockServer().stop()
