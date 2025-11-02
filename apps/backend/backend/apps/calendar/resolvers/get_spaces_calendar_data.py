"""
backend.apps.calendar.resolvers.get_spaces_calendar_data
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_edit_mode import (
    ExtractedBookingEditMode,
)
from backend.apps.calendar.extractors.extracted_calendar_data import (
    ExtractedCalendarData,
)
from backend.apps.calendar.signals.calendar_data_listed import (
    CalendarDataListed,
)
from backend.apps.calendar.stores.spaces_calendar_data import (
    SpacesCalendarData,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_ids import ExtractedSpaceIds
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _reading_flow(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_booking_edit_mode': ExtractedBookingEditMode(),
                'extracted_calendar_data': ExtractedCalendarData(),
                'extracted_space_ids': ExtractedSpaceIds(),
                'extracted_venue_id': ExtractedVenueId(),
                'listed': CalendarDataListed(),
                'spaces_calendar_data': SpacesCalendarData(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'spaces_calendar_data': [
                        'db_connected',
                        'extracted_space_ids',
                        'extracted_calendar_data',
                        'extracted_venue_id',
                        'extracted_booking_edit_mode',
                    ]
                }
            }
        )
    )


@Resolver('Query.get_spaces_calendar_data')
@ChainWrapper(read_only=True)
async def resolve_get_spaces_calendar_data(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning calendar data for the specified venue spaces.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _reading_flow(conn).resolved(intro)
    return outro.response
