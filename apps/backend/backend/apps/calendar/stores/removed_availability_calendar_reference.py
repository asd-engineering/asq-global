"""
backend.apps.calendar.stores.removed_availability_calendar_reference
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.calendar.stores.protocols import CalendarProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class RemovedAvailabilityCalendarReference(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    CalendarProtocol |
    ExtractedCalendarRequestFieldsProtocol -> (
        RemovedAvailabilityCalendarReference
    ) -> SpacesAvailabilityProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/calendar/queries/removed_availability_calendar_reference.sql'
    )

    # Inputs
    _calendar: CalendarProtocol
    _db_connected: DBConnectedProtocol
    _extracted_calendar_request_fields: ExtractedCalendarRequestFieldsProtocol

    async def output(self) -> SpacesAvailabilityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._calendar.calendar:
            # nothing to rollback
            return SpacesAvailabilityProtocol(spaces_availability=[])

        if (
            not self._extracted_calendar_request_fields.calendar_request_fields.has_rollback_selected
        ):
            # nothing to rollback
            return SpacesAvailabilityProtocol(spaces_availability=[])

        sql_values = self._prepare_sql_values()

        try:
            await self.run_query('execute_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity='calendar',
                error_text=str(exc),
            ) from exc
        else:
            return SpacesAvailabilityProtocol(spaces_availability=[])

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        calendar_id = funcs.cast(
            self._calendar.calendar.calendar_id, 'varchar'
        )
        space_id = funcs.cast(
            self._extracted_calendar_request_fields.calendar_request_fields.space_id,
            'int',
        )

        return {
            'calendar_id': calendar_id,
            'space_id': space_id,
        }
