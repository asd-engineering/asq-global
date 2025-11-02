"""
backend.apps.booking.mutations.booking_request_declining
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_cancellation_fields import (
    ExtractedBookingCancellationFields,
)
from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.signals.read import Read
from backend.apps.booking.stores.declined_booking import DeclinedBookingRequest
from backend.apps.booking.stores.specific_booking import SpecificBooking
from backend.apps.booking.validators.allowed_declining import (
    AllowedBookingRequestDeclining,
)
from backend.apps.calendar.stores.all_calendars import AllCalendarsByBookingId
from backend.apps.calendar.stores.calendar_client import CalendarClients
from backend.apps.calendar.stores.deleted_calendar_event import (
    DeletedCalendarBookingEvent,
)
from backend.apps.calendar.stores.space_calendar_access import (
    MultipleSpaceCalendarAccess,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def declining_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Flow for booking request declining by vendor
    """

    return (
        Reflow()
        .with_components(
            {
                'all_calendars_by_booking_id': AllCalendarsByBookingId(),
                'allowed_declining': AllowedBookingRequestDeclining(),
                'calendar_clients': CalendarClients(),
                'db_connected': DBConnector(connection),
                'declined_booking': DeclinedBookingRequest(),
                'deleted_calendar_booking_event': DeletedCalendarBookingEvent(),
                'extracted_cancellation_fields': ExtractedBookingCancellationFields(),
                'extracted_booking_id': ExtractedBookingId(),
                'multiple_space_calendar_access': MultipleSpaceCalendarAccess(),
                'read': Read(),
                'specific_booking': SpecificBooking(),
                'specific_order': SpecificOrderByBookingId(),
            }
        )
        .with_relations(
            {
                'read': {
                    'declined_booking': [
                        'db_connected',
                        'extracted_cancellation_fields',
                        {
                            'specific_booking': [
                                'db_connected',
                                'extracted_booking_id',
                            ]
                        },
                        {
                            'allowed_declining': [
                                'specific_booking',
                                {
                                    'specific_order': [
                                        'extracted_booking_id',
                                        'db_connected',
                                    ],
                                },
                            ]
                        },
                    ],
                    # delete booking event from all related external synchronized space calendars
                    'deleted_calendar_booking_event': [
                        'declined_booking',
                        {
                            # initialize calendar clients
                            'calendar_clients': [
                                'db_connected',
                                {
                                    # get all synchronized calendars related to the requested space
                                    'all_calendars_by_booking_id': [
                                        'declined_booking',
                                        'db_connected',
                                    ],
                                    # get access tokens to all related calendars
                                    'multiple_space_calendar_access': [
                                        'db_connected',
                                        'declined_booking',
                                    ],
                                },
                            ],
                        },
                        'all_calendars_by_booking_id',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.booking_decline_by_vendor')
@ChainWrapper
async def booking_decline_by_vendor(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation for declining the booking request by the vendor
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await declining_flow(conn, ctx).resolved(intro)
    return outro.response
