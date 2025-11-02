"""
backend.apps.calendar.stores.space_calendar_event
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingsProtocol
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarRequestFieldsProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.models import SpaceAvailability
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpaceCalendarAvailability(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCalendarRequestFieldsProtocol -> (
        SpaceCalendarAvailability
    ) -> SpacesAvailabilityProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/space_availability_events.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _request_fields: ExtractedCalendarRequestFieldsProtocol

    async def output(self) -> SpacesAvailabilityProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            availability_records = await self.run_query(
                'fetch_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'space_id': self._request_fields.calendar_request_fields.space_id
                },
            ) from exc
        else:
            return SpacesAvailabilityProtocol(
                spaces_availability=[
                    SpaceAvailability(**event)
                    for event in availability_records
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(
            self._request_fields.calendar_request_fields.space_id, 'int'
        )

        return {
            'space_id': space_id,
        }


class SpaceCalendarBookings(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedCalendarRequestFieldsProtocol -> (
        SpaceCalendarBookings
    ) -> BookingsProtocol
    """

    SQL_FILE_PATH: str = 'apps/calendar/queries/space_booking_events.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _request_fields: ExtractedCalendarRequestFieldsProtocol

    async def output(self) -> BookingsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            bookings = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'space_id': self._request_fields.calendar_request_fields.space_id
                },
            ) from exc
        else:
            return BookingsProtocol(
                bookings=[BookingModel(**booking) for booking in bookings]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(
            self._request_fields.calendar_request_fields.space_id, 'int'
        )

        return {
            'space_id': space_id,
        }
