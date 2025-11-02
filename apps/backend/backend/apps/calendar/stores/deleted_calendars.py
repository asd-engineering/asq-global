"""
backend.apps.calendar.stores.deleted_calendars
"""

from typing import Any, Dict

from buildpg import V, Values

from backend.apps.calendar.models import CalendarModel
from backend.apps.calendar.stores.protocols import (
    CalendarsProtocol,
    DeletedCalendarsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.main import logger
from backend.reflow import Flowable
from backend.utils import exceptions


class DeletedCalendars(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    CalendarsProtocol -> (
        DeletedCalendars
    ) -> DeletedCalendarsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/deleted_calendars.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _external_calendars: CalendarsProtocol

    # State
    _raise_error: bool

    def __init__(self, raise_error: bool = True, *args, **kwargs):
        """
        Producing strongly typed output for other step-components
        """

        super().__init__(*args, **kwargs)
        self._raise_error = raise_error

    async def output(self) -> DeletedCalendarsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        deleted_calendar_ids = sql_values.pop('deleted_calendar_ids')
        if not deleted_calendar_ids:
            # no deleted calendars
            return DeletedCalendarsProtocol(calendars=[])

        try:
            deleted_calendars = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            logger.error(
                f'Error deleting space calendars\n'
                f'Calendars: {self._external_calendars.calendars}\n'
                f'Component: {self.__class__.__name__}\n'
                f'Error: {str(exc)}'
            )

            if self._raise_error:
                raise exceptions.RecordCreatingError(
                    entity='calendar',
                    error_text=str(exc),
                    error_meta={'deleted_calendar_ids': deleted_calendar_ids},
                ) from exc
            else:
                return DeletedCalendarsProtocol(calendars=[])
        else:
            return DeletedCalendarsProtocol(
                calendars=[
                    CalendarModel(**calendar) for calendar in deleted_calendars
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        deleted_calendar_ids = [
            calendar.calendar_id
            for calendar in self._external_calendars.calendars
            if calendar.calendar_deleted
        ]
        if deleted_calendar_ids:
            where_clause = V('sc.calendar_id').in_(
                Values(*deleted_calendar_ids)
            )
        else:
            where_clause = None

        return {
            'deleted_calendar_ids': deleted_calendar_ids,
            'where': where_clause,
        }
