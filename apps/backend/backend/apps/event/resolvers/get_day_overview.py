"""
backend.apps.event.resolvers.get_day_overview
"""

from typing import Any, Dict, List, Optional, Union

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.event.signals.day_overview_listed import DayOverviewListed
from backend.apps.event.stores.day_overview import DayOverview
from backend.apps.event.types import EventNames
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def get_day_overview_listing(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'day_overview': DayOverview(),
                'db_connected': DBConnector(connection),
                'extracted_venue_id': ExtractedVenueId(),
                'listed': DayOverviewListed(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'day_overview': ['db_connected', 'extracted_venue_id'],
                }
            }
        )
    )


@Resolver('Query.get_day_overview')
@Resolver('EventNotification.day_overview_bookings')
@ChainWrapper(read_only=True)
async def resolve_get_day_overview(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Union[Dict[str, Any], List]:
    """
    Resolver in charge of returning the current day overview.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    event_name = intro.request.get('event_name')
    if event_name and event_name != EventNames.DAY_OVERVIEW:
        return []

    outro = await get_day_overview_listing(conn).resolved(intro)
    return outro.response
