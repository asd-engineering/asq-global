"""
backend.apps.booking_history.stores.specific_booking_history
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking_history.models import BookingHistoryModel
from backend.apps.booking_history.stores.protocols import (
    BookingHistoryProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificBookingHistory(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    BookingIdProtocol -> (
        SpecificBookingHistory
    ) -> BookingHistoryProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/booking_history/queries/specific_booking_history.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol

    async def output(self) -> BookingHistoryProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            booking_history = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return BookingHistoryProtocol(
                booking_history=[
                    BookingHistoryModel(**history)
                    for history in booking_history
                ],
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = self._extracted_booking_id.booking_id

        return {
            'booking_id': funcs.cast(booking_id, 'int'),
        }
