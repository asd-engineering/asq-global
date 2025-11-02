"""
backend.apps.base.resources.healthcheck
"""

import http
from typing import Any

from aiohttp import web

from backend.utils.permissions import AllowAny
from backend.utils.views import action


class HealthCheck:
    """
    Mixin which adds an action to check the server health
    """

    @action(r'', 'GET', permissions=AllowAny)
    async def health_check(self, *args: Any, **kwargs: Any) -> web.Response:
        """
        Responds 200 OK to the health check request
        """

        return web.json_response({}, status=http.HTTPStatus.OK)
