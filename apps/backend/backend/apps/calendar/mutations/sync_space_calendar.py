"""
backend.apps.calendar.mutations.sync_space_calendar
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.calendar.extractors.extracted_calendar_fields import (
    ExtractedCalendarRequestFields,
)
from backend.apps.calendar.signals.synchronized import (
    SynchronizedExistingCalendarSignal,
)
from backend.apps.calendar.stores.all_calendars import (
    AllExternalCalendars,
)
from backend.apps.calendar.stores.calendar_availability import (
    CalendarToAvailabilitySync,
)
from backend.apps.calendar.stores.calendar_client import CalendarClient
from backend.apps.calendar.stores.calendar_events import (
    CalendarEventsByCalendarId,
)
from backend.apps.calendar.stores.created_availability_calendar_reference import (
    CreatedAvailabilityCalendarReference,
)
from backend.apps.calendar.stores.created_calendar import (
    CreatedAccountSpaceCalendar,
)
from backend.apps.calendar.stores.created_calendar_event import (
    CreatedCalendarBookings,
    CreatedCalendarAvailability,
)
from backend.apps.calendar.stores.created_calendar_notification_channel import (
    CreatedCalendarNotificationChannel,
)
from backend.apps.calendar.stores.deleted_calendars import DeletedCalendars
from backend.apps.calendar.stores.space_calendar_access import (
    SingleSpaceCalendarAccess,
)
from backend.apps.calendar.stores.space_calendar_event import (
    SpaceCalendarBookings,
    SpaceCalendarAvailability,
)
from backend.apps.calendar.stores.specific_calendar import (
    SpecificExternalCalendarById,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _synchronization_flow(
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
                'analytics_webhook': AnalyticsWebhook(request=request),
                'calendar_client': CalendarClient(request=request),
                'calendar_events': CalendarEventsByCalendarId(),
                'calendar_to_availability_sync': CalendarToAvailabilitySync(
                    only_new_events=False
                ),
                'created_account_space_calendar': CreatedAccountSpaceCalendar(
                    request=request
                ),
                'created_availability_calendar_reference': CreatedAvailabilityCalendarReference(),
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
                'deleted_calendars': DeletedCalendars(),
                'extracted_calendar_fields': ExtractedCalendarRequestFields(),
                'single_space_calendar_access': SingleSpaceCalendarAccess(
                    request=request
                ),
                'space_calendar_availability_events': SpaceCalendarAvailability(),
                'space_calendar_booking_events': SpaceCalendarBookings(),
                'specific_external_calendar': SpecificExternalCalendarById(),
                'synchronized': SynchronizedExistingCalendarSignal(),
            }
        )
        .with_relations(
            {
                'synchronized': [
                    {
                        # create account-space-calendar relation
                        'created_account_space_calendar': [
                            'db_connected',
                            'extracted_calendar_fields',
                            {
                                # get the selected external calendar object
                                'specific_external_calendar': [
                                    'extracted_calendar_fields',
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
                            },
                        ],
                        # create notification channel for the synchronized calendar
                        'created_calendar_notification_channel': 'calendar_client',
                        # export space availability events to the external calendar
                        'created_calendar_availability': [
                            'calendar_client',
                            'created_account_space_calendar',
                            {
                                # get all space availability events
                                'space_calendar_availability_events': [
                                    'db_connected',
                                    'extracted_calendar_fields',
                                ]
                            },
                        ],
                        # import external calendar events to the space availability
                        'calendar_to_availability_sync': [
                            {
                                # get all external calendar events
                                'calendar_events': [
                                    'calendar_client',
                                    'created_account_space_calendar',
                                    'extracted_calendar_fields',
                                ],
                                'deleted_calendars': [
                                    'db_connected',
                                    {
                                        'all_external_calendars': 'calendar_client'
                                    },
                                ],
                            },
                            'db_connected',
                        ],
                        # export space booking events to the external calendar
                        'created_calendar_bookings': [
                            'calendar_client',
                            'created_account_space_calendar',
                            'db_connected',
                            {
                                # get all space booking events
                                'space_calendar_booking_events': [
                                    'db_connected',
                                    'extracted_calendar_fields',
                                ]
                            },
                        ],
                        # create availability slots references to the calendar ID
                        # to be able to roll back subscription
                        'created_availability_calendar_reference': [
                            'calendar_to_availability_sync',
                            'created_account_space_calendar',
                            'db_connected',
                        ],
                        # push analytics data
                        'analytics_webhook': [
                            'created_account_space_calendar',
                        ],
                    }
                ]
            }
        )
    )


@Resolver('Mutation.sync_space_calendar')
@ChainWrapper
async def sync_space_calendar(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of executing the space calendar synchronization with the selected external calendar.
    All active events are pulled from the provided external calendar and created internally as space availability slots.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _synchronization_flow(conn, ctx).resolved(intro)
    return outro.response
