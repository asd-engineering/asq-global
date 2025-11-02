"""
backend.server_utils.setup_subscription_state
"""

from aiohttp import web

from backend.utils.graphql_subscription_state import GraphQLSubscriptionState


async def setup_subscription_state(app: web.Application) -> None:
    """
    Initialize global subscriptions state class
    """

    await GraphQLSubscriptionState().populate(app)
