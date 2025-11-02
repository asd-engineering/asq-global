"""
backend.apps.base.protocols
"""

from typing import Any, Dict, List, Optional, Union

from aiohttp import web
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.utils.graphql_request_context import GraphQLRequestContext


@dataclass(config=ArbitraryValidationConfig)
class IntroProtocol:
    """
    Typify the output data of the step-component
    """

    request: web.Request


@dataclass(config=ArbitraryValidationConfig)
class GraphIntroProtocol:
    """
    Typify the output data of the step-component
    """

    request: Union[Dict[str, Any], web.Request]
    context: GraphQLRequestContext


@dataclass(config=ArbitraryValidationConfig)
class OutroProtocol:
    """
    Typify the output data of the step-component
    """

    response: Optional[web.Response]
    is_ready: bool


@dataclass(config=ArbitraryValidationConfig)
class GraphOutroProtocol:
    """
    Typify the output data of the step-component
    """

    response: Optional[Union[List[Dict[str, Any]], Dict[str, Any]]]
    is_ready: bool
