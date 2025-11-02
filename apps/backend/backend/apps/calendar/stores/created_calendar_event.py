"""
backend.apps.calendar.stores.created_calendar_event
"""

import functools
import json
from datetime import datetime
from typing import Any, Dict, List

import asyncio

from buildpg import V, Values, funcs
from pycronofy import Client

from backend.apps.account.models import AccountModel
from backend.apps.account.types import LocaleType
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import (
    BookingsProtocol,
    BookingProtocol,
)
from backend.apps.calendar.models import CalendarEventModel
from backend.apps.calendar.stores.protocols import (
    CalendarEventsProtocol,
    CalendarProtocol,
    CalendarNotificationProtocol,
    CalendarClientProtocol,
    CalendarClientsProtocol,
    CalendarsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.main import settings, logger
from backend.reflow import Flowable
from backend.utils import exceptions
from backend.utils.i18n.translator import t


def generate_event(
    space_details: Dict[str, Any], locale: LocaleType, booking: BookingModel
):
    """
    Generate booking event details for the external calendar.
    """

    booker_name = f"{space_details['first_name'] or ''} {space_details['last_name'] or ''}\n"
    booker_email = f"{space_details['email']}\n"
    booker_phone = f"{space_details['phone'] or ''}\n"
    booking_attendees = (
        f"{t(locale, 'common', 'common.seating_capacity')}: "  # translated capacity
        f"{space_details['seating_capacity'] or ''}\n"
    )
    booking_description = f"{booking.meeting_description or ''}\n"
    booking_order_items = '\n'.join(
        t(
            locale,
            'filter',
            f"filter.facility.{order_item['service_name']}.title",
        )
        + ': '
        + f"{order_item['quantity']}"
        for order_item in space_details['order_items']
        if order_item['service_name']
    )  # translated order items
    space_name = (
        space_details.get('internal_name') or space_details['space_name']
    )
    locale_prefix = f'{locale.lower()}/' if locale != LocaleType.NL else ''
    event_description = t(
        locale,
        'calendar',
        'calendar.event.automatically_generated',
    )  # translated event description

    return {
        'event_id': booking.booking_hash,
        'summary': booking.meeting_name,
        'description': (
            f'{settings.SITE_URL}/{locale_prefix}bookings/{booking.booking_id}\n'
            f'{booker_name}'
            f'{booker_email}'
            f'{booker_phone}'
            f'{booking_attendees}'
            f'{booking_description}'
            f'{booking_order_items}'
            f'\n{event_description}'
        ),
        'start': datetime.fromtimestamp(booking.slot_start),
        'end': datetime.fromtimestamp(booking.slot_end),
        'url': f'{settings.SITE_URL}/bookings/{booking.booking_id}',
        'tzid': settings.DEFAULT_TIMEZONE,
        'location': {
            'description': space_name,
            'lat': str(space_details['latitude']),
            'long': str(space_details['longitude']),
        },
    }


class BookingToMultipleCalendars(Flowable, SQLReadingMixin):
    """
    BookingProtocol |
    DBConnectedProtocol |
    CalendarClientsProtocol |
    CalendarsProtocol ->
        BookingToMultipleCalendars
     -> CalendarEventsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/calendar_event_details.sql'

    # Inputs
    _booking: BookingProtocol
    _db_connected: DBConnectedProtocol
    _calendar_clients: CalendarClientsProtocol
    _calendars: CalendarsProtocol

    async def output(self) -> CalendarEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._booking.booking
            or not self._calendars.calendars
            or settings.CRONOFY_DISABLED
            or not self._calendar_clients.clients
        ):
            return CalendarEventsProtocol(calendar_events=[])

        events = []
        sql_values = self._prepare_sql_values()

        try:
            space_details = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity='calendar',
                error_text=str(exc),
            ) from exc

        calendar_id_client_mapping = {
            client.calendar_id: client.client
            for client in self._calendar_clients.clients
        }

        # for any synchronized calendar get the appropriate client and push the event
        for calendar in self._calendars.calendars:
            client = calendar_id_client_mapping.get(calendar.calendar_id)
            if not client:
                # continue iteration, no active client found
                continue

            # generate event payload
            try:
                event = generate_event(
                    space_details,
                    calendar.profile_locale,
                    self._booking.booking,
                )
            except Exception as exc:
                """
                Do not raise an exception here because the booking flow must not be blocked. Just issue a
                warning that calendar event was not generated and skip the push.

                TODO: Notify admins or user?
                """
                logger.warning(
                    f'The push event for calendar with ID {calendar.calendar_id} was not generated correctly.'
                )
                logger.warning(str(exc))
                continue

            try:
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    functools.partial(
                        client.upsert_event,
                        calendar_id=calendar.calendar_id,
                        event=event,
                    ),
                )

                event['calendar_id'] = calendar.calendar_id
                event['deleted'] = False
                events.append(CalendarEventModel(**event))
            except Exception as exc:
                logger.warning(
                    f'The booking event for calendar with ID {calendar.calendar_id} was not pushed.'
                )
                logger.warning(str(exc))

        return CalendarEventsProtocol(calendar_events=events)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('b.booking_id') == funcs.cast(
            self._booking.booking.booking_id, 'int'
        )

        return {
            'where': where_clause,
        }


class AvailabilityToMultipleCalendars(Flowable):
    """
    SpacesAvailabilityProtocol |
    CalendarsProtocol |
    CalendarClientsProtocol -> (
        AvailabilityToMultipleCalendars
    ) -> CalendarEventsProtocol
    """

    # Inputs
    _calendar_clients: CalendarClientsProtocol
    _calendars: CalendarsProtocol
    _spaces_availability: SpacesAvailabilityProtocol

    async def output(self) -> CalendarEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        events = []

        calendars = self._calendars.calendars
        clients = self._calendar_clients.clients
        spaces_availability = self._spaces_availability.spaces_availability
        if (
            not calendars
            or not clients
            or not spaces_availability
            or settings.CRONOFY_DISABLED
        ):
            return CalendarEventsProtocol(calendar_events=[])

        calendar_id_client_mapping = {
            client.calendar_id: client.client for client in clients
        }

        for calendar in calendars:
            calendar_id = calendar.calendar_id
            for slot in spaces_availability:
                client = calendar_id_client_mapping.get(calendar_id)
                if not client:
                    # no client found for the calendar
                    continue

                if slot.space_id == calendar.space_id:
                    event_id = slot.space_availability_id
                    event_uid = slot.calendar_event_uid
                    is_parent_calendar = slot.calendar_id == calendar_id

                    if not slot.is_opened:
                        event = {
                            'start': datetime.fromtimestamp(
                                float(slot.slot_from)
                            ),
                            'end': datetime.fromtimestamp(float(slot.slot_to)),
                        }

                        if is_parent_calendar:
                            event['event_uid'] = str(event_uid)
                            event['summary'] = slot.slot_name
                            event['description'] = slot.slot_description
                        else:
                            event['event_id'] = str(event_id)
                            event['summary'] = slot.slot_description
                            event['description'] = t(
                                'en',
                                'calendar',
                                'event.automatically_generated',
                            )

                        # upsert calendar event if the slot is closed
                        await self._upsert_event(client, calendar_id, event)
                        event['calendar_id'] = calendar_id
                        event['deleted'] = False
                        events.append(CalendarEventModel(**event))
                    else:
                        if is_parent_calendar:
                            await self._delete_external_event(
                                client, calendar_id, event_uid
                            )
                        else:
                            # delete event from calendar if the slot is opened
                            await self._delete_event(
                                client, calendar_id, str(event_id)
                            )

        return CalendarEventsProtocol(calendar_events=events)

    @staticmethod
    async def _upsert_event(
        client: Client, calendar_id: str, event: Dict[str, Any]
    ) -> None:
        """
        Upsert external calendar event.
        """

        loop = asyncio.get_event_loop()

        try:
            await loop.run_in_executor(
                None,
                functools.partial(
                    client.upsert_event,
                    calendar_id=calendar_id,
                    event=event,
                ),
            )
        except Exception as exc:
            logger.warning(
                'Availability event was not pushed to the external calendar'
            )
            logger.warning(exc)

    @staticmethod
    async def _delete_event(
        client: Client, calendar_id: str, event_id: str
    ) -> None:
        """
        Delete event from the external calendar.
        """

        loop = asyncio.get_event_loop()

        try:
            await loop.run_in_executor(
                None,
                functools.partial(
                    client.delete_event,
                    calendar_id=calendar_id,
                    event_id=event_id,
                ),
            )
        except Exception as exc:
            logger.warning(
                'Availability event has not been deleted from the external calendar'
            )
            logger.warning(exc)

    @staticmethod
    async def _delete_external_event(
        client: Client, calendar_id: str, event_uid: str
    ) -> None:
        """
        Delete external event from the external calendar.
        """

        loop = asyncio.get_event_loop()

        try:
            await loop.run_in_executor(
                None,
                functools.partial(
                    client.delete_external_event,
                    calendar_id=calendar_id,
                    event_uid=event_uid,
                ),
            )
        except Exception as exc:
            logger.warning(
                'External event has not been deleted from the external calendar'
            )
            logger.warning(exc)


class CreatedCalendarBookings(Flowable, SQLReadingMixin):
    """
    BookingProtocol |
    BookingsProtocol |
    CalendarProtocol |
    DBConnectedProtocol |
    CalendarNotificationProtocol |
    CalendarClientProtocol -> (
        CreatedCalendarBookings
    ) -> CalendarEventsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/calendar_event_details.sql'

    # Inputs
    _booking: BookingProtocol
    _bookings: BookingsProtocol
    _calendar: CalendarProtocol
    _calendar_client: CalendarClientProtocol
    _db_connected: DBConnectedProtocol
    _notification: CalendarNotificationProtocol

    def is_active(self) -> bool:
        """
        Define the component readiness.
        """

        return (
            hasattr(self, '_calendar')
            and hasattr(self, '_calendar_client')
            and hasattr(self, '_db_connected')
            and (hasattr(self, '_booking') or hasattr(self, '_bookings'))
        )

    async def output(self) -> CalendarEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        bookings = []
        if hasattr(self, '_bookings'):
            bookings = self._bookings.bookings
        elif hasattr(self, '_booking') and self._booking.booking:
            bookings = [self._booking.booking]

        if (
            not self._calendar.calendar
            or settings.CRONOFY_DISABLED
            or not self._calendar_client.client
            or not bookings
        ):
            return CalendarEventsProtocol(calendar_events=[])

        account: AccountModel = self._request.get('account')
        account_locale = account.locale
        bookings.sort(key=lambda x: x.booking_id)
        booking_ids = [booking.booking_id for booking in bookings]
        sql_values = self._prepare_sql_values(booking_ids)

        try:
            space_details = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        # sort space details by the booking ID
        space_details.sort(key=lambda x: x['booking_id'])

        events = []
        for index, booking in enumerate(bookings, start=0):
            try:
                details = space_details[index]
                booker_name = f"{details['first_name'] or ''} {details['last_name'] or ''}\n"
                booker_email = f"{details['email']}\n"
                booker_phone = f"{details['phone'] or ''}\n"
                booking_attendees = (
                    f"{t(account_locale, 'common', 'common.seating_capacity')}: "  # translated capacity
                    f"{details['seating_capacity'] or ''}\n"
                )
                booking_description = f"{booking.meeting_description or ''}\n"
                booking_order_items = '\n'.join(
                    t(
                        account_locale,
                        'filter',
                        f"filter.facility.{order_item['service_name']}.title",
                    )
                    + ': '
                    + f"{order_item['quantity']}"
                    for order_item in details['order_items']
                    if order_item['service_name']
                )  # translated order items
                locale_prefix = (
                    f'{account_locale.lower()}/'
                    if account_locale != LocaleType.NL
                    else ''
                )
                event_description = t(
                    account_locale, 'calendar', 'event.automatically_generated'
                )

                event = {
                    'event_id': booking.booking_hash,
                    'summary': booking.meeting_name,
                    'description': (
                        f'{settings.SITE_URL}/{locale_prefix}bookings/{booking.booking_id}\n'
                        f'{booker_name}'
                        f'{booker_email}'
                        f'{booker_phone}'
                        f'{booking_attendees}'
                        f'{booking_description}'
                        f'{booking_order_items}'
                        f'\n{event_description}'
                    ),
                    'start': datetime.fromtimestamp(booking.slot_start),
                    'end': datetime.fromtimestamp(booking.slot_end),
                    'url': f'{settings.SITE_URL}/bookings/{booking.booking_id}',
                    'tzid': settings.DEFAULT_TIMEZONE,
                    'location': {
                        'description': space_details[index]['space_name'],
                        'lat': str(space_details[index]['latitude']),
                        'long': str(space_details[index]['longitude']),
                    },
                }

                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    functools.partial(
                        self._calendar_client.client.upsert_event,
                        calendar_id=self._calendar.calendar.calendar_id,
                        event=event,
                    ),
                )

                event['calendar_id'] = self._calendar.calendar.calendar_id
                event['deleted'] = False
                events.append(CalendarEventModel(**event))
            except Exception as exc:
                logger.error(
                    f'Error in upserting booking as external calendar event\n'
                    f'Component: {self.__class__.__name__}\n'
                    f'Error: {str(exc)}'
                )
                raise exceptions.FailedServiceCallError(
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                    error_meta={
                        'calendar_id': self._calendar.calendar.calendar_id
                    },
                ) from exc
        return CalendarEventsProtocol(calendar_events=events)

    @staticmethod
    def _prepare_sql_values(booking_ids: List[int]) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('b.booking_id').in_(Values(*booking_ids))

        return {
            'where': where_clause,
        }


class CreatedCalendarAvailability(Flowable):
    """
    CalendarClientProtocol |
    CalendarProtocol |
    SpacesAvailabilityProtocol -> (
        CreatedCalendarAvailability
    ) -> CalendarEventsProtocol
    """

    # Inputs
    _calendar: CalendarProtocol
    _calendar_client: CalendarClientProtocol
    _spaces_availability: SpacesAvailabilityProtocol

    async def output(self) -> CalendarEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._calendar.calendar
            or settings.CRONOFY_DISABLED
            or not self._spaces_availability.spaces_availability
        ):
            # nothing to update
            return CalendarEventsProtocol(calendar_events=[])

        account: AccountModel = self._request.get('account')
        account_locale = account.locale
        events = []

        for (
            availability_event
        ) in self._spaces_availability.spaces_availability:
            event_id = availability_event.space_availability_id
            event_uid = availability_event.calendar_event_uid
            is_parent_calendar = (
                availability_event.calendar_id
                == self._calendar.calendar.calendar_id
            )

            event = {
                'summary': availability_event.slot_name
                or t(
                    account_locale,
                    'booking',
                    'booking.availability.legend.month.week-closed',
                ),
                'start': datetime.fromtimestamp(availability_event.slot_from),
                'end': datetime.fromtimestamp(availability_event.slot_to),
                'description': availability_event.slot_description
                or t(
                    account_locale,
                    'calendar',
                    'event.automatically_generated',
                ),
            }

            if is_parent_calendar:
                event['event_uid'] = event_uid
            else:
                event['event_id'] = str(event_id)

            loop = asyncio.get_event_loop()

            try:
                await loop.run_in_executor(
                    None,
                    functools.partial(
                        self._calendar_client.client.upsert_event,
                        calendar_id=self._calendar.calendar.calendar_id,
                        event=event,
                    ),
                )

                event['calendar_id'] = self._calendar.calendar.calendar_id
                event['deleted'] = False
                events.append(CalendarEventModel(**event))
            except Exception as exc:
                logger.error(
                    f'Error in upserting availability as external calendar event\n'
                    f'Component: {self.__class__.__name__}\n'
                    f'Error: {str(exc)}'
                    f'Calendar ID: {self._calendar.calendar.calendar_id}'
                    f'Calendar event: {json.dumps(event)}'
                )
        return CalendarEventsProtocol(calendar_events=events)
