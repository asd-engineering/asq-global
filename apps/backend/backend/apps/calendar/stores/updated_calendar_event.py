"""
backend.apps.calendar.stores.updated_calendar_event
"""

import functools

import asyncio
import json
from typing import Any, Dict

from buildpg import Values, funcs, MultipleValues

from backend.apps.account.stores.protocols import AccountProtocol
from backend.apps.account.types import LocaleType
from backend.apps.calendar.stores.protocols import (
    CalendarEventsProtocol,
    CalendarClientsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.space.models import SpaceAvailability
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.main import logger
from backend.reflow import Flowable
from backend.utils.i18n.translator import t


class RestoredCalendarAvailabilityEvents(Flowable, SQLReadingMixin):
    """
    CalendarEventsProtocol |
    CalendarClientsProtocol |
    DBConnectedProtocol |
    AccountProtocol ->
        RestoredCalendarAvailabilityEvents
    ) -> SpacesAvailabilityProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/calendar/queries/conflicting_availability_events.sql'
    )

    # Inputs
    _calendar_events: CalendarEventsProtocol
    _calendar_clients: CalendarClientsProtocol
    _db_connected: DBConnectedProtocol
    _extracted_account: AccountProtocol

    async def output(self) -> SpacesAvailabilityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._calendar_events.calendar_events
            or not self._calendar_clients.clients
        ):
            # nothing to update
            return SpacesAvailabilityProtocol(spaces_availability=[])

        sql_values = self._prepare_sql_values()
        values = sql_values.get('values')
        pending_for_update_events = sql_values.pop('pending_for_update_events')
        if not pending_for_update_events or not values:
            # nothing to update
            return SpacesAvailabilityProtocol(spaces_availability=[])

        try:
            # get events which have conflicts with the existing availability or booking records
            conflicting_events = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            logger.error(
                f'Error restoring calendar availability events\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            return SpacesAvailabilityProtocol(spaces_availability=[])
        else:
            conflicting_events = [dict(event) for event in conflicting_events]
            event_map = {
                conflicting_event['calendar_event_uid']: {
                    'start': conflicting_event['slot_from'],
                    'end': conflicting_event['slot_to'],
                    'uid': conflicting_event['calendar_event_uid'],
                }
                for conflicting_event in conflicting_events
            }
        if not conflicting_events:
            # nothing to update in the calendar if no conflicting events
            return SpacesAvailabilityProtocol(spaces_availability=[])

        calendar_id_client_mapping = {
            client.calendar_id: client.client
            for client in self._calendar_clients.clients
        }

        restored_events = []
        account_locale = (
            self._extracted_account.account.locale
            if self._extracted_account.account
            else LocaleType.NL.value
        )
        loop = asyncio.get_event_loop()

        try:
            # iterate over the pending for update events
            # if any of the event maps with the conflicting event -
            # restore the event to the previous state and push back to the calendar
            for conflicting_event in conflicting_events:
                for pending_event in pending_for_update_events:
                    if conflicting_event['calendar_event_uid'] == (
                        pending_event.event_id or pending_event.event_uid
                    ):
                        pending_event.start = event_map[
                            pending_event.event_id or pending_event.event_uid
                        ]['start']
                        pending_event.end = event_map[
                            pending_event.event_id or pending_event.event_uid
                        ]['end']
                        pending_event.attendees = None
                        pending_event.summary = pending_event.summary or t(
                            account_locale,
                            'booking',
                            'booking.availability.legend.month.week-closed',
                        )
                        pending_event.description = (
                            pending_event.description
                            or t(
                                account_locale,
                                'calendar',
                                'event.automatically_generated',
                            )
                        )

                        client = calendar_id_client_mapping.get(
                            pending_event.calendar_id
                        )
                        if not client:
                            continue

                        await loop.run_in_executor(
                            None,
                            functools.partial(
                                client.upsert_event,
                                calendar_id=pending_event.calendar_id,
                                event=json.loads(pending_event.json()),
                            ),
                        )
                        restored_events.append(
                            SpaceAvailability(**conflicting_event)
                        )
        except Exception as exc:
            logger.error(
                f'Error restoring calendar availability events\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )

        return SpacesAvailabilityProtocol(spaces_availability=restored_events)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        # How to define the external event is updated:
        # 1) The event has `event_uid` and no `event_id` (for externally created availability events) or
        #    has no `event_uid` and has `event_id` as digit (for internally created availability events)
        # 2) The event has `deleted` flag set to `False`
        # 3) The event `created` and `updated` timestamp are not equal.
        # If the event matches all 3 conditions above it must be inserted as a closed availability slot.

        # External calendar events pending for update
        # - must have no `event_id` and have `event_uid` instead or have only `event_id` as a digits
        pending_for_update_events = [
            event
            for event in self._calendar_events.calendar_events
            if not event.deleted
            and event.updated != event.created
            and (
                (not event.event_id and event.event_uid)
                or (
                    not event.event_uid
                    and event.event_id
                    and event.event_id.isdigit()
                )
            )
        ]

        values = [
            Values(
                calendar_id=funcs.cast(event.calendar_id, 'varchar'),
                slot_from=funcs.cast(event.start, 'timestamptz'),
                slot_to=funcs.cast(event.end, 'timestamptz'),
                is_opened=funcs.cast(False, 'boolean'),
                calendar_event_uid=funcs.cast(
                    event.event_id or event.event_uid, 'varchar'
                ),
            )
            for event in pending_for_update_events
        ]
        if pending_for_update_events:
            multiple_values = MultipleValues(*values)
        else:
            multiple_values = []

        return {
            'pending_for_update_events': pending_for_update_events,
            'values': multiple_values,
        }


class RestoredCalendarBookingEvents(Flowable, SQLReadingMixin):
    """
    CalendarEventsProtocol |
    CalendarClientsProtocol |
    DBConnectedProtocol ->
        RestoredCalendarBookingEvents
    ) -> CalendarEventsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/conflicting_booking_events.sql'

    # Inputs
    _calendar_events: CalendarEventsProtocol
    _calendar_clients: CalendarClientsProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> CalendarEventsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            not self._calendar_events.calendar_events
            or not self._calendar_clients.clients
        ):
            # nothing to update
            return CalendarEventsProtocol(calendar_events=[])

        sql_values = self._prepare_sql_values()
        booking_hashes = sql_values.get('hashes')
        updated_booking_events = sql_values.pop('updated_booking_events')
        if not updated_booking_events or not booking_hashes:
            # nothing to update
            return CalendarEventsProtocol(calendar_events=[])

        try:
            bookings = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            logger.error(
                f'Error restoring calendar booking events\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            # update is impossible without database records
            return CalendarEventsProtocol(calendar_events=[])
        else:
            # create event_id - booking slots map
            event_map = {
                booking['booking_hash']: {
                    'start': booking['booking_start'],
                    'end': booking['booking_end'],
                }
                for booking in bookings
            }

        calendar_id_client_mapping = {
            client.calendar_id: client.client
            for client in self._calendar_clients.clients
        }

        # restore previous event slots
        restored_events = []
        try:
            for event in updated_booking_events:
                event.start = event_map[event.event_id]['start']
                event.end = event_map[event.event_id]['end']
                event.attendees = None

                client = calendar_id_client_mapping.get(event.calendar_id)
                if not client:
                    continue

                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    functools.partial(
                        client.upsert_event,
                        calendar_id=event.calendar_id,
                        event=json.loads(event.json()),
                    ),
                )

                restored_events.append(event)
        except Exception as exc:
            logger.error(
                f'Error restoring calendar booking events\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )

        return CalendarEventsProtocol(calendar_events=restored_events)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        # Booking event is the event which has the booking hash as the `event_id`
        updated_booking_events = [
            event
            for event in self._calendar_events.calendar_events
            if event.event_id and not event.event_id.isdigit()
        ]
        booking_hashes = [event.event_id for event in updated_booking_events]
        if not booking_hashes:
            # nothing to update
            return {
                'updated_booking_events': updated_booking_events,
                'hashes': None,
            }

        hashes = Values(*booking_hashes)

        return {
            'hashes': hashes,
            'updated_booking_events': updated_booking_events,
        }


class UpdatedCalendarAvailabilityEvents(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    CalendarEventsProtocol |
    SpacesAvailabilityProtocol ->
        UpdatedCalendarAvailabilityEvents
    ) -> SpacesAvailabilityProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/calendar/queries/updated_availability_events.sql'
    )

    # Inputs
    _calendar_events: CalendarEventsProtocol
    _db_connected: DBConnectedProtocol
    _spaces_availability: SpacesAvailabilityProtocol

    async def output(self) -> SpacesAvailabilityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._calendar_events.calendar_events:
            # nothing to update
            return SpacesAvailabilityProtocol(spaces_availability=[])

        sql_values = self._prepare_sql_values()
        values = sql_values.get('values')
        pending_for_update_events = sql_values.pop('pending_for_update_events')
        if not pending_for_update_events or not values:
            # nothing to update
            return SpacesAvailabilityProtocol(spaces_availability=[])

        try:
            updated_events = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            logger.error(
                f'Error updating calendar availability events\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )
            return SpacesAvailabilityProtocol(spaces_availability=[])
        else:
            return SpacesAvailabilityProtocol(
                spaces_availability=[
                    SpaceAvailability(**event) for event in updated_events
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        # How to define the external event is updated:
        # 1) The event has `event_uid` and no `event_id` (for externally created availability events) or
        #    has no `event_uid` and has `event_id` as digit (for internally created availability events)
        # 2) The event has `deleted` flag set to `False`
        # 3) The event `created` and `updated` timestamp are not equal.
        # If the event matches all 3 conditions above it must be inserted as a closed availability slot.

        # External calendar events pending for update
        # - must have no `event_id` and have `event_uid` instead or have only `event_id` as a digits
        pending_for_update_events = [
            event
            for event in self._calendar_events.calendar_events
            if not event.deleted
            and event.updated != event.created
            and (
                (not event.event_id and event.event_uid)
                or (event.event_id and event.event_id.isdigit())
            )
        ]
        values = [
            Values(
                slot_from=funcs.cast(event.start, 'timestamptz'),
                slot_to=funcs.cast(event.end, 'timestamptz'),
                calendar_event_uid=funcs.cast(
                    event.event_id or event.event_uid, 'varchar'
                ),
                slot_name=funcs.cast(event.summary, 'varchar'),
                slot_description=funcs.cast(event.description, 'varchar'),
            )
            for event in pending_for_update_events
        ]
        if pending_for_update_events:
            multiple_values = MultipleValues(*values)
        else:
            multiple_values = []

        conflicting_ids = [
            funcs.cast(availability.space_availability_id, 'int')
            for availability in self._spaces_availability.spaces_availability
        ]
        conflicting_ids_values = (
            Values(*conflicting_ids) if conflicting_ids else Values(0)
        )
        conflicting_ids_values = conflicting_ids_values

        return {
            'conflicting_ids_values': conflicting_ids_values,
            'pending_for_update_events': pending_for_update_events,
            'values': multiple_values,
        }
