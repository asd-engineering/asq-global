"""
backend.apps.booking.mutations.booking_meeting_update
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.extractors.extracted_booking_meeting_fields import (
    ExtractedBookingMeetingFields,
)
from backend.apps.booking.signals.read import Read
from backend.apps.booking.stores.deleted_bookings import (
    DeletedBookingsOnChangeRequestCreation,
)
from backend.apps.booking.stores.updated_booking import UpdatedBookingMeeting
from backend.apps.calendar.stores.all_calendars import AllCalendarsByBookingId
from backend.apps.calendar.stores.calendar_client import CalendarClients
from backend.apps.calendar.stores.created_calendar_event import (
    BookingToMultipleCalendars,
)
from backend.apps.calendar.stores.space_calendar_access import (
    MultipleSpaceCalendarAccess,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _updating_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_calendars_by_booking_id': AllCalendarsByBookingId(),
                'booking_to_multiple_calendars': BookingToMultipleCalendars(),
                'calendar_clients': CalendarClients(),
                'db_connected': DBConnector(connection),
                'deleted_bookings': DeletedBookingsOnChangeRequestCreation(),
                'extracted_booking_id': ExtractedBookingId(),
                'extracted_booking_meeting_fields': ExtractedBookingMeetingFields(),
                'multiple_space_calendar_access': MultipleSpaceCalendarAccess(),
                'read': Read(),
                'updated_booking_meeting': UpdatedBookingMeeting(),
            }
        )
        .with_relations(
            {
                'read': {
                    # update booking details
                    'updated_booking_meeting': [
                        'extracted_booking_id',
                        'extracted_booking_meeting_fields',
                        'db_connected',
                    ],
                    # push booking event to all related external synchronized space calendars
                    'booking_to_multiple_calendars': [
                        'updated_booking_meeting',
                        'db_connected',
                        {
                            # initialize calendar clients
                            'calendar_clients': [
                                'db_connected',
                                {
                                    # get all synchronized calendars related to the booked space
                                    'all_calendars_by_booking_id': [
                                        'updated_booking_meeting',
                                        'db_connected',
                                    ],
                                    # get access tokens to all related calendars
                                    'multiple_space_calendar_access': [
                                        'db_connected',
                                        'updated_booking_meeting',
                                    ],
                                },
                            ],
                        },
                        'all_calendars_by_booking_id',
                    ],
                    # remove all pending change requests or original booking
                    'deleted_bookings': [
                        'db_connected',
                        'updated_booking_meeting',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.update_booking_meeting')
@ChainWrapper
async def update_booking_meeting(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of updating existing booking meeting information.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _updating_flow(conn, ctx).resolved(intro)
    return outro.response
