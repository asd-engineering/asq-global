"""
backend.apps.calendar.mutations.create_space_calendar
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId,
)
from backend.apps.calendar.extractors.extracted_calendar_fields import (
    ExtractedCalendarRequestFields,
)
from backend.apps.calendar.signals.synchronized import (
    SynchronizedNewCalendarSignal,
)
from backend.apps.calendar.stores.all_calendars import (
    AllExternalCalendars,
)
from backend.apps.calendar.stores.calendar_client import CalendarClient
from backend.apps.calendar.stores.created_calendar import CreatedCalendar
from backend.apps.calendar.stores.created_calendar_event import (
    CreatedCalendarBookings,
    CreatedCalendarAvailability,
)
from backend.apps.calendar.stores.created_calendar_notification_channel import (
    CreatedCalendarNotificationChannel,
)
from backend.apps.calendar.stores.space_calendar_access import (
    SingleSpaceCalendarAccess,
)
from backend.apps.calendar.stores.space_calendar_event import (
    SpaceCalendarBookings,
    SpaceCalendarAvailability,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.stores.specific_space import SpecificCalendarSpace
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _creation_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_external_calendars': AllExternalCalendars(),
                'calendar_client': CalendarClient(request=request),
                'created_calendar': CreatedCalendar(request=request),
                'created_calendar_availability': CreatedCalendarAvailability(
                    request=request
                ),
                'created_calendar_bookings': CreatedCalendarBookings(
                    request=request
                ),
                'created_calendar_notification_channel': CreatedCalendarNotificationChannel(
                    request=request
                ),
                'db_connected': DBConnector(connection),
                'extracted_account_id': ExtractedAccountId(),
                'extracted_calendar_fields': ExtractedCalendarRequestFields(),
                'single_space_calendar_access': SingleSpaceCalendarAccess(
                    request=request
                ),
                'space_calendar_availability_events': SpaceCalendarAvailability(),
                'space_calendar_booking_events': SpaceCalendarBookings(),
                'specific_space': SpecificCalendarSpace(),
                'synchronized': SynchronizedNewCalendarSignal(),
            }
        )
        .with_relations(
            {
                'synchronized': [
                    {
                        # export all space booking events to the external calendar
                        'created_calendar_bookings': [
                            'calendar_client',
                            'db_connected',
                            {
                                # get all space booking events
                                'space_calendar_booking_events': [
                                    'db_connected',
                                    'extracted_calendar_fields',
                                ],
                                # create external calendar
                                'created_calendar': [
                                    'db_connected',
                                    'calendar_client',
                                    'extracted_calendar_fields',
                                    {
                                        # get all external user calendars
                                        'all_external_calendars': [
                                            {
                                                # calendar client init
                                                'calendar_client': [
                                                    'db_connected',
                                                    {
                                                        'single_space_calendar_access': [
                                                            'db_connected',
                                                            'extracted_calendar_fields',
                                                        ],
                                                    },
                                                    'extracted_calendar_fields',
                                                ],
                                            },
                                        ],
                                        # get space object
                                        'specific_space': [
                                            'db_connected',
                                            'extracted_calendar_fields',
                                            'extracted_account_id',
                                        ],
                                    },
                                ],
                                # create notification channel for the newly created calendar
                                'created_calendar_notification_channel': [
                                    'calendar_client',
                                ],
                            },
                        ],
                        # export all space availability events to the external calendar
                        'created_calendar_availability': [
                            'calendar_client',
                            'created_calendar',
                            {
                                # get all space availability events
                                'space_calendar_availability_events': [
                                    'db_connected',
                                    'extracted_calendar_fields',
                                ]
                            },
                        ],
                    },
                    'created_calendar',
                ]
            }
        )
    )


@Resolver('Mutation.create_space_calendar')
@ChainWrapper
async def create_space_calendar(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of creating a new external calendar and all space events migration to it.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _creation_flow(conn, ctx).resolved(intro)
    return outro.response
