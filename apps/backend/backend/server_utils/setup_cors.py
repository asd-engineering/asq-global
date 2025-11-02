"""
backend.server_utils.setup_cors
"""

from collections import defaultdict
from typing import Any, Dict

import aiohttp_cors
from aiohttp import web


async def setup_cors(app: web.Application) -> None:
    """
    Setup CORS rules for application.
    """

    route_methods: Dict[str, Any] = defaultdict(list)

    cors = aiohttp_cors.setup(app)
    app_routes = list(app.router.routes())

    # First gather all the allowed methods for all the routes in a list
    for route in app_routes:
        route_name = route.resource.canonical  # type: ignore
        route_methods[route_name].append(route.method)

    # Then add CORS rules to each of the routes
    for route in app_routes:
        cors.add(
            route,
            {
                '*': aiohttp_cors.ResourceOptions(
                    allow_credentials=True,
                    expose_headers='*',
                    allow_headers='*',
                    allow_methods=route_methods[route.resource.canonical],  # type: ignore
                )
            },
        )
