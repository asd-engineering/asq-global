"""
backend.apps.calendar.stores.deleted_calendar_event
"""

import functools

import asyncio

from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.types import BookingStatusTypes
from backend.apps.calendar.stores.protocols import (
    CalendarEventsProtocol,
    CalendarsProtocol,
    CalendarClientsProtocol,
)
from backend.main import settings, logger
from backend.reflow import Flowable


class DeletedCalendarBookingEvent(Flowable):
    """
    BookingProtocol |
    CalendarsProtocol |
    CalendarClientsProtocol -> (
        DeletedCalendarBookingEvent
    ) -> CalendarEventsProtocol
    """

    # Inputs
    _booking: BookingProtocol
    _calendars: CalendarsProtocol
    _calendar_clients: CalendarClientsProtocol

    async def output(self) -> CalendarEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        events = []

        if (
            not self._booking.booking
            or not self._calendars.calendars
            or not self._calendar_clients.clients
            or settings.CRONOFY_DISABLED
            or (
                self._booking.booking.origin_id
                and self._booking.booking.booking_status
                not in (BookingStatusTypes.PAID, BookingStatusTypes.PENDING)
            )
        ):
            # exit, nothing to export
            return CalendarEventsProtocol(calendar_events=events)

        calendar_id_client_mapping = {
            client.calendar_id: client.client
            for client in self._calendar_clients.clients
        }

        # for any synchronized calendar get the appropriate client and delete the event
        for calendar in self._calendars.calendars:
            calendar_id = calendar.calendar_id
            client = calendar_id_client_mapping.get(calendar_id)
            if not client:
                # continue iteration, no active client found
                continue

            try:
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    functools.partial(
                        client.delete_event,
                        calendar_id=calendar.calendar_id,
                        event_id=self._booking.booking.booking_hash,
                    ),
                )
            except Exception as exc:
                logger.warning(
                    f'The booking event for calendar with ID {calendar.calendar_id} was not deleted.'
                )
                logger.warning(str(exc))

        return CalendarEventsProtocol(calendar_events=events)
