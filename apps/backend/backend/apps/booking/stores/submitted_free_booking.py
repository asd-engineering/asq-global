"""
backend.apps.booking.stores.submitted_free_booking
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.validators.protocols import (
    AllowedFreeBookingProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SubmittedFreeBooking(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingIdProtocol |
    AllowedFreeBookingProtocol -> ( SubmittedFreeBooking ) ->
        BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/submitted_free_booking.sql'

    # Inputs
    _allowed_free_booking: AllowedFreeBookingProtocol
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol

    async def output(self) -> BookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            booking = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'booking_id': self._extracted_booking_id.booking_id
                },
            ) from exc
        else:
            return BookingProtocol(
                booking=BookingModel(**booking) if booking else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(self._extracted_booking_id.booking_id, 'int')

        return {
            'booking_id': booking_id,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._allowed_free_booking.is_allowed:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text='Free booking is not allowed',
                error_meta={
                    'booking_id': self._extracted_booking_id.booking_id
                },
            )
