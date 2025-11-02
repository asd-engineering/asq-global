"""
backend.apps.calendar.stores.created_availability_calendar_reference
"""

from typing import Any, Dict

from buildpg import funcs, MultipleValues, Values

from backend.apps.calendar.stores.protocols import CalendarProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.apps.space.models import SpaceAvailability
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedAvailabilityCalendarReference(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    CalendarProtocol |
    SpacesAvailabilityProtocol -> (
        CreatedAvailabilityCalendarReference
    ) -> SpacesAvailabilityProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/calendar/queries/created_availability_calendar_reference.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _calendar: CalendarProtocol
    _spaces_availability: SpacesAvailabilityProtocol

    async def output(self) -> SpacesAvailabilityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._spaces_availability.spaces_availability:
            # nothing to insert
            return SpacesAvailabilityProtocol(spaces_availability=[])

        sql_values = self._prepare_sql_values()

        try:
            created_availability_reference = await self.run_query(
                'fetch_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpacesAvailabilityProtocol(
                spaces_availability=[
                    SpaceAvailability(**event)
                    for event in created_availability_reference
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        calendar_id = funcs.cast(
            self._calendar.calendar.calendar_id, 'varchar'
        )
        values = [
            Values(
                space_availability_id=funcs.cast(
                    availability.space_availability_id, 'int'
                ),
                calendar_id=funcs.cast(
                    self._calendar.calendar.calendar_id, 'varchar'
                ),
            )
            for availability in self._spaces_availability.spaces_availability
        ]
        multiple_values = MultipleValues(*values)

        return {
            'calendar_id': calendar_id,
            'values': multiple_values,
        }
