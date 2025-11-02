"""
backend.apps.calendar.stores.calendar_events
"""

import functools

import asyncio
import datetime

import pytz

from backend.apps.calendar.extractors.protocols import (
    ExtractedNotificationDetailsProtocol,
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.stores.protocols import (
    CalendarEventsProtocol,
    CalendarsProtocol,
    CalendarClientProtocol,
    CalendarProtocol,
    CalendarClientsProtocol,
)
from backend.main import logger, settings
from backend.reflow import Flowable
from backend.utils import exceptions


class NotificationEvents(Flowable):
    """
    ExtractedNotificationDetailsProtocol |
    CalendarClientsProtocol |
    CalendarsProtocol -> (
        NotificationEvents
    ) -> CalendarEventsProtocol
    """

    # Inputs
    _calendars: CalendarsProtocol
    _calendar_clients: CalendarClientsProtocol
    _notification_details: ExtractedNotificationDetailsProtocol

    async def output(self) -> CalendarEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        notification_details = self._notification_details.notification_details
        calendars = self._calendars.calendars
        clients = self._calendar_clients.clients
        events = []
        loop = asyncio.get_event_loop()

        if (
            not calendars
            or not clients
            or not notification_details
            or settings.CRONOFY_DISABLED
        ):
            return CalendarEventsProtocol(calendar_events=[])

        changes_since = notification_details.notification.changes_since
        calendar_id_client_mapping = {
            client.calendar_id: client.client for client in clients
        }

        for calendar in calendars:
            calendar_id = calendar.calendar_id
            client = calendar_id_client_mapping.get(calendar_id)
            if not client:
                # continue iteration, no active client found
                continue

            try:
                paginated_events = await loop.run_in_executor(
                    None,
                    functools.partial(
                        client.read_events,
                        last_modified=changes_since,
                        include_deleted=True,
                        calendar_ids=(calendar_id,),
                    ),
                )

                new_events = paginated_events.all()
                events.extend(new_events)
            except Exception as exc:
                logger.error(
                    f'Error reading notification events for calendar ID: {calendar_id}\n'
                    f'Component: {self.__class__.__name__}\n'
                    f'Error: {str(exc)}'
                )
        return CalendarEventsProtocol(calendar_events=events)


class CalendarEventsByCalendarId(Flowable):
    """
    ExtractedCalendarRequestFieldsProtocol |
    CalendarClientProtocol |
    CalendarProtocol -> (
        CalendarEventsByCalendarId
    ) -> CalendarEventsProtocol
    """

    # Inputs
    _calendar_client: CalendarClientProtocol
    _external_calendar: CalendarProtocol
    _extracted_calendar_request_fields: ExtractedCalendarRequestFieldsProtocol

    async def output(self) -> CalendarEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = (
            self._extracted_calendar_request_fields.calendar_request_fields
        )
        calendar_id = fields.calendar_id

        if not calendar_id:
            # nothing to update
            return CalendarEventsProtocol(calendar_events=[])

        client = self._calendar_client.client
        calendar_ids = (calendar_id,)

        # read all active (not deleted) calendar events with a 2 weeks offset to the past
        offset = datetime.datetime.now(tz=pytz.utc) - datetime.timedelta(
            weeks=2
        )

        try:
            events = client.read_events(
                from_date=offset,
                calendar_ids=calendar_ids,
                include_deleted=False,
            ).all()
        except Exception as exc:
            logger.error(
                f'Error reading calendar events\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            raise exceptions.FailedServiceCallError(
                entity='calendar',
                error_text=str(exc),
            ) from exc

        return CalendarEventsProtocol(calendar_events=events)
