"""
backend.apps.booking.stores.original_booking
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import (
    BookingProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class OriginalBooking(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingIdProtocol |
    GraphIntroProtocol -> SpecificBooking -> BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/original_booking.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol
    _graph_into_protocol: GraphIntroProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return hasattr(self, '_db_connected') and hasattr(
            self, '_extracted_booking_id'
        )

    async def output(self) -> BookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_booking_id.booking_id:
            return BookingProtocol(booking=None)

        sql_values = self._prepare_sql_values()

        try:
            booking = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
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
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'booking_id': booking_id,
            'timezone': timezone,
        }
