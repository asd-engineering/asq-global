"""
backend.server_utils.setup_graphql_engine
"""

from pathlib import Path
from typing import Any, List

import tartiflette
from aiohttp import web
from tartiflette_aiohttp import register_graphql_handlers

from backend.main import settings
from backend.main.middlewares import graphql_context_factory
from backend.utils import exceptions
from backend.utils.misc import get_graph_modules_docstrings


def collect_engine_modules() -> List[str]:
    """
    Collects all the Tartiflette engine modules
    """

    return get_graph_modules_docstrings()


def create_graphql_engine() -> Any:
    """
    Create Tartiflette Engine instance (raw, not baked yet)
    SDL files are collected recursively from the given folder
    """

    # collect SDL files and initialize the Tartiflette Engine
    sdl_directory = f'{Path(__file__).parents[1]}/apps'
    modules = collect_engine_modules()
    return tartiflette.create_engine(
        sdl=sdl_directory,
        modules=modules,
        error_coercer=exceptions.error_coercer,  # type: ignore
    )


def setup_graphql_engine(app: web.Application) -> None:
    """
    Setup GraphQL engine.
    """

    engine = create_graphql_engine()

    # https://tartiflette.io/docs/api-aiohttp/getting-started#enable-graphiql-handler
    register_graphql_handlers(
        app,
        engine=engine,
        graphiql_enabled=settings.DEBUG,
        executor_http_methods=['POST'],
        context_factory=graphql_context_factory,
        subscription_ws_endpoint='/graphql_ws/',  # TODO: Move to settings
    )
