"""
backend.apps.calendar.stores.spaces_calendar_data
"""

from typing import Any, Dict

from buildpg import funcs, Values, V

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingEditModeProtocol,
)
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarDataProtocol,
)
from backend.apps.calendar.models import CalendarDataModel
from backend.apps.calendar.stores.protocols import SpacesCalendarDataProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdsProtocol
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class SpacesCalendarData(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdsProtocol |
    ExtractedCalendarDataProtocol |
    ExtractedBookingEditModeProtocol |
    ExtractedVenueIdProtocol -> (
        SpacesCalendarData
    ) -> SpacesCalendarDataProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/spaces_calendar_data.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_calendar_data: ExtractedCalendarDataProtocol
    _extracted_space_ids: ExtractedSpaceIdsProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> SpacesCalendarDataProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            calendar_data = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SpacesCalendarDataProtocol(
                calendar_data=[
                    CalendarDataModel(**calendar) for calendar in calendar_data
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        if self._extracted_space_ids.space_ids:
            where_clause = V('s.space_id').in_(
                Values(*self._extracted_space_ids.space_ids)
            )
        elif self._extracted_venue_id.venue_id:
            where_clause = V('v.venue_id') == self._extracted_venue_id.venue_id
        else:
            where_clause = V('true')

        booking_id = funcs.cast(
            self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            if self._extracted_booking_edit_mode.booking_edit_mode
            else None,
            'int',
        )
        first_month = funcs.cast(
            self._extracted_calendar_data.months[0], 'int'
        )
        last_month = funcs.cast(
            self._extracted_calendar_data.months[-1], 'int'
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')
        week = funcs.cast(self._extracted_calendar_data.week, 'int')
        year = funcs.cast(self._extracted_calendar_data.year, 'int')

        return {
            'booking_id': booking_id,
            'first_month': first_month,
            'last_month': last_month,
            'timezone': timezone,
            'week': week,
            'where': where_clause,
            'year': year,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if (
            not self._extracted_space_ids.space_ids
            and not self._extracted_venue_id.venue_id
        ):
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_type=exceptions.ErrorTypes.VALIDATION,
                error_text='Neither space IDs nor venue ID is provided',
            )
