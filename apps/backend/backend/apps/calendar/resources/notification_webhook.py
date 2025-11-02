"""
backend.apps.calendar.resources.notification_webhook
"""

from aiohttp import web
from asyncpg.pool import PoolConnectionProxy

from backend.apps.account.extractors.extracted_account import (
    ExtractedNotificationAccount,
)
from backend.apps.base.protocols import IntroProtocol
from backend.apps.calendar.extractors.extracted_notification_details import (
    ExtractedNotificationDetails,
)
from backend.apps.calendar.signals.updated import Updated
from backend.apps.calendar.stores.all_calendars import (
    AllAccountCalendars,
    AllExternalCalendars,
    # AllCalendarsBySpaceIds,
)
from backend.apps.calendar.stores.calendar_availability import (
    CalendarToAvailabilitySync,
)
from backend.apps.calendar.stores.calendar_client import CalendarClients
from backend.apps.calendar.stores.calendar_events import NotificationEvents
from backend.apps.calendar.stores.saved_webhook_payload import (
    SavedWebhookPayload,
)

# from backend.apps.calendar.stores.created_calendar_event import (
#     AvailabilityToMultipleCalendars,
# )
from backend.apps.calendar.stores.deleted_calendars import DeletedCalendars
from backend.apps.calendar.stores.space_calendar_access import (
    MultipleSpaceCalendarAccess,
)
from backend.apps.calendar.stores.updated_calendar_event import (
    RestoredCalendarAvailabilityEvents,
    RestoredCalendarBookingEvents,
    UpdatedCalendarAvailabilityEvents,
)
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.db_transaction_wrapper import (
    db_transaction_wrapper,
)
from backend.reflow import Reflow
from backend.utils import exceptions
from backend.utils.permissions import AllowAny
from backend.utils.views import action


class NotificationWebhook:
    """
    Mixin which adds an action to react on the event changes in the external calendar
    """

    @action(
        r'calendar/notification/{account_id:\d+}/',
        'POST',
        permissions=AllowAny,
    )
    async def update_calendar_event(
        self, request: web.Request
    ) -> web.Response:
        """
        Receives the event push notification and modifies the related booking if needed.
        """

        intro = IntroProtocol(request)
        outro = await db_transaction_wrapper(
            lambda connection: (
                self._updating_flow(connection, request).resolved(intro)
            ),
            request.app['pool'],
            global_transaction=True,
        )

        if outro.is_ready and outro.response is not None:
            return outro.response

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity=self.__class__.__name__,
            error_text=f'{self.__class__.__name__} flow is not completed',
        )

    @staticmethod
    def _updating_flow(
        connection: PoolConnectionProxy, request: web.Request
    ) -> Reflow:
        """
        Constructing sequence of step-components
        """

        return (
            Reflow()
            .with_components(
                {
                    'all_account_calendars': AllAccountCalendars(),
                    # 'all_calendars_by_space_ids': AllCalendarsBySpaceIds(),
                    'all_external_calendars': AllExternalCalendars(
                        raise_error=False
                    ),
                    # 'calendar_clients_for_export': CalendarClients(),
                    'calendar_clients_for_import': CalendarClients(
                        raise_error=False
                    ),
                    'calendar_to_availability_sync': CalendarToAvailabilitySync(
                        only_new_events=True,
                        raise_error=False,
                    ),
                    # 'created_availability_to_multiple_calendars': AvailabilityToMultipleCalendars(),
                    'db_connected': DBConnector(connection),
                    'deleted_calendars': DeletedCalendars(raise_error=False),
                    'extracted_notification_account': ExtractedNotificationAccount(
                        raise_error=False
                    ),
                    'extracted_notification_details': ExtractedNotificationDetails(),
                    # 'multiple_space_calendar_access_for_export': MultipleSpaceCalendarAccess(),
                    'multiple_space_calendar_access_for_import': MultipleSpaceCalendarAccess(
                        raise_error=False
                    ),
                    'notification_events': NotificationEvents(),
                    'saved_webhook_payload': SavedWebhookPayload(
                        request=request
                    ),
                    'restored_calendar_availability_events': RestoredCalendarAvailabilityEvents(),
                    'restored_calendar_booking_events': RestoredCalendarBookingEvents(),
                    'updated': Updated(),
                    # 'updated_availability_to_multiple_calendars': AvailabilityToMultipleCalendars(),
                    'updated_calendar_availability_events': UpdatedCalendarAvailabilityEvents(),
                }
            )
            .with_relations(
                {
                    'updated': [
                        {
                            # import new external events to the space availability
                            'calendar_to_availability_sync': [
                                'db_connected',
                                {
                                    # get all calendar events related to the push notification
                                    'notification_events': [
                                        'extracted_notification_details',
                                        {
                                            # calendar clients init
                                            'calendar_clients_for_import': [
                                                {
                                                    # get access tokens
                                                    'multiple_space_calendar_access_for_import': [
                                                        'db_connected',
                                                        {
                                                            # get account
                                                            'extracted_notification_account': [
                                                                'db_connected',
                                                                'extracted_notification_details',
                                                            ]
                                                        },
                                                    ],
                                                    # get all account related synchronized calendars
                                                    'all_account_calendars': [
                                                        'db_connected',
                                                        'extracted_notification_account',
                                                    ],
                                                },
                                                'db_connected',
                                            ],
                                        },
                                        'all_account_calendars',
                                    ],
                                    # refresh is_deleted flags for user space calendars
                                    'deleted_calendars': [
                                        'db_connected',
                                        {
                                            # get all external calendars
                                            'all_external_calendars': 'calendar_clients_for_import'
                                        },
                                    ],
                                },
                            ],
                            # restore booking events in case they were changed in the external calendar
                            'saved_webhook_payload': 'notification_events',
                            'restored_calendar_booking_events': [
                                'db_connected',
                                'calendar_clients_for_import',
                                'notification_events',
                            ],
                            # update availability events which don't overlap with other events
                            'updated_calendar_availability_events': [
                                'db_connected',
                                'notification_events',
                                {
                                    # restore availability events if they overlap with other events
                                    'restored_calendar_availability_events': [
                                        'db_connected',
                                        'calendar_clients_for_import',
                                        'notification_events',
                                        'extracted_notification_account',
                                    ],
                                },
                            ],
                            # push availability events created externally to all synchronized calendars
                            # (team members)
                            # TODO: Disabled until team member calendar sync is implemented
                            # 'created_availability_to_multiple_calendars': [
                            #     'calendar_to_availability_sync',
                            #     'all_calendars_by_space_ids',
                            #     {
                            #         'calendar_clients_for_export': [
                            #             {
                            #                 # get access tokens to all related calendars
                            #                 'multiple_space_calendar_access_for_export': [
                            #                     'db_connected',
                            #                     'calendar_to_availability_sync',
                            #                 ],
                            #                 # get all synchronized calendars related to the spaces involved
                            #                 'all_calendars_by_space_ids': [
                            #                     'calendar_to_availability_sync',
                            #                     'db_connected',
                            #                 ],
                            #             },
                            #             'db_connected',
                            #         ]
                            #     },
                            # ],
                            # push updated availability events to all other synchronized calendars
                            # TODO: Disabled until team member calendar sync is implemented
                            # 'updated_availability_to_multiple_calendars': [
                            #     'updated_calendar_availability_events',
                            #     'all_calendars_by_space_ids',
                            #     {
                            #         'calendar_clients_for_export': [
                            #             {
                            #                 # get access tokens to all related calendars
                            #                 'multiple_space_calendar_access_for_export': [
                            #                     'db_connected',
                            #                     'updated_calendar_availability_events',
                            #                 ],
                            #                 # get all synchronized calendars related to the spaces involved
                            #                 'all_calendars_by_space_ids': [
                            #                     'updated_calendar_availability_events',
                            #                     'db_connected',
                            #                 ],
                            #             },
                            #             'db_connected',
                            #         ]
                            #     },
                            # ],
                        }
                    ]
                }
            )
        )
