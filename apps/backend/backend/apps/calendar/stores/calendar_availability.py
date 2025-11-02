"""
backend.apps.calendar.stores.calendar_availability
"""

from typing import Any, Dict

from buildpg import funcs, Values, MultipleValues

from backend.apps.calendar.stores.protocols import (
    CalendarEventsProtocol,
    DeletedCalendarsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.models import SpaceAvailability
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.main import logger
from backend.reflow import Flowable
from backend.utils import exceptions


class CalendarToAvailabilitySync(Flowable, SQLReadingMixin):
    """
    CalendarEventsProtocol |
    DBConnectedProtocol |
    DeletedCalendarsProtocol -> (
        CalendarToAvailabilitySync
    ) -> SpacesAvailabilityProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/calendar_availability.sql'

    # Inputs
    _calendar_events: CalendarEventsProtocol
    _db_connected: DBConnectedProtocol
    _deleted_calendars: DeletedCalendarsProtocol

    # State
    _only_new_events: bool
    _raise_error: bool

    def __init__(self, only_new_events: bool = True, raise_error: bool = True):
        """
        Producing strongly typed output for other step-components
        """

        super().__init__()
        self._only_new_events = only_new_events
        self._raise_error = raise_error

    async def output(self) -> SpacesAvailabilityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        deleted_calendars_ids = [
            calendar.calendar_id
            for calendar in self._deleted_calendars.calendars
        ]

        if not self._calendar_events.calendar_events:
            # nothing to update:
            return SpacesAvailabilityProtocol(spaces_availability=[])

        for event in self._calendar_events.calendar_events:
            if event.calendar_id in deleted_calendars_ids:
                # if the event is related to the deleted calendar then remove it from pending events
                self._calendar_events.calendar_events.remove(event)

        sql_values = self._prepare_sql_values()
        combined_slots = sql_values.pop('combined_slots')

        if not combined_slots:
            return SpacesAvailabilityProtocol(spaces_availability=[])

        try:
            records = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            logger.error(
                f'Error adding external calendar events to space availability\n'
                f'Calendar events: {self._calendar_events.calendar_events}\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )

            if self._raise_error:
                raise exceptions.RecordReadingError(
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc
            else:
                return SpacesAvailabilityProtocol(spaces_availability=[])
        else:
            return SpacesAvailabilityProtocol(
                spaces_availability=[
                    SpaceAvailability(**event) for event in records
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        closed_slots = [
            Values(
                calendar_id=funcs.cast(event.calendar_id, 'varchar'),
                slot_from=funcs.cast(event.start, 'timestamptz'),
                slot_to=funcs.cast(event.end, 'timestamptz'),
                is_opened=funcs.cast(False, 'boolean'),
                calendar_event_uid=funcs.cast(event.event_uid, 'varchar'),
                slot_name=funcs.cast(event.summary, 'varchar'),
                slot_description=funcs.cast(event.description, 'varchar'),
            )
            for event in self._calendar_events.calendar_events
            if not event.deleted  # event must not be deleted
            and not event.event_id  # external event has no event_id
            # For the calendar synchronization mutation flow the `updated` and `created` timestamps
            # of the external event can be any, all the external events must be imported.
            # But for the notification webhook flow only new external events must be imported so
            # `updated` and `created` timestamps of the external event must be equal.
            and (
                event.updated == event.created
                if self._only_new_events
                else True
            )
            and event.start != event.end
        ]

        # When the event is deleted externally the respective availability slot must be opened.
        opened_slots = [
            Values(
                calendar_id=funcs.cast(event.calendar_id, 'varchar'),
                slot_from=funcs.cast(event.start, 'timestamptz'),
                slot_to=funcs.cast(event.end, 'timestamptz'),
                is_opened=funcs.cast(True, 'boolean'),
                calendar_event_uid=funcs.cast(
                    event.event_id or event.event_uid, 'varchar'
                ),
                slot_name=funcs.cast(None, 'varchar'),
                slot_description=funcs.cast(None, 'varchar'),
            )
            for event in self._calendar_events.calendar_events
            if event.deleted  # event must be deleted
            and (
                (
                    not event.event_id and event.event_uid
                )  # can have only `event_uid`
                or (
                    event.event_id and event.event_id.isdigit()
                )  # can have `event_id` as digit
            )
            and event.start != event.end
        ]
        combined_slots = closed_slots + opened_slots

        if combined_slots:
            multiple_values = MultipleValues(*combined_slots)
        else:
            multiple_values = None

        return {
            'combined_slots': combined_slots,
            'values': multiple_values,
        }
