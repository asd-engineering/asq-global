"""
backend.utils.graphql_request_context
"""

from typing import Any


class GraphQLRequestContext(dict):
    """
    The object in the GraphQL request that acts both as a classic python dictionary
    and a class instance.

    Instance attributes can be accessed with the dot:
    ctx = GraphQLRequestContext()
    print(ctx.app) -> <Application 0x7ff8d40a6210>

    And also they can be accessed by a dictionary key:
    print(ctx['app']) ->  <Application 0x7ff8d40a6210>

    To set the instance attribute the assignment via the dot is used:
    ctx.pool = asyncpg.create_pool()
    print(ctx.pool) -> <PoolConnectionProxy 0x7fd3d41b6830>

    To delete the instance attribute - the dot is used:
    del ctx.pool
    print(ctx.pool) -> AttributeError
    """

    def __getattr__(self, key: Any) -> Any:
        try:
            return self[key]
        except KeyError as exc:
            raise AttributeError(exc) from exc

    def __setattr__(self, key: Any, value: Any) -> None:
        self[key] = value

    def __delattr__(self, key: Any) -> None:
        try:
            del self[key]
        except KeyError as exc:
            raise AttributeError(exc) from exc

    def __repr__(self) -> str:
        return f'<GraphQLRequestContext {dict.__repr__(self)}>'
