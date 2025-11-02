"""
backend.apps.space.resolvers.specific_space
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.account_id import AccountId
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.event.types import EventNames
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space.stores.specific_space import SpecificSpaceById
from backend.apps.space.signals.read import Read
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def space_reading_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'account_id': AccountId(),
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'read': Read(),
                'specific_space': SpecificSpaceById(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_space': [
                        'account_id',
                        'db_connected',
                        'extracted_space_id',
                    ]
                }
            }
        )
    )


@Resolver('Query.specific_space')
@Resolver('FavoriteSpace.space')
@Resolver('Booking.space')
@Resolver('EventNotification.space')
@Resolver('Coupon.space')
@ChainWrapper(read_only=True)
async def resolve_get_space(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning space information.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']
    event_name = intro.request.get('event_name')
    space_id = intro.request.get('space_id')

    if (
        event_name
        and event_name
        in (
            EventNames.FIRST_VENUE_CREATED,
            EventNames.FIRST_SPACE_CREATED,
        )
        or not space_id
    ):
        return None

    outro = await space_reading_flow(conn).resolved(intro)
    return outro.response
