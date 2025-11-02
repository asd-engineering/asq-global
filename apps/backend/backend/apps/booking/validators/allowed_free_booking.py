"""
backend.apps.booking.validators.allowed_free_booking
"""
from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking.validators.protocols import (
    AllowedFreeBookingProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllowedFreeBooking(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingIdProtocol -> (
        AllowedFreeBooking
    ) -> AllowedFreeBookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/allowed_free_booking.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol

    async def output(self) -> AllowedFreeBookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            is_allowed = await self.run_query('fetchval_b', **sql_values)
        except Exception as exc:
            raise exceptions.JsonBadRequest(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'booking_id': self._extracted_booking_id.booking_id
                },
            ) from exc
        else:
            return AllowedFreeBookingProtocol(is_allowed=bool(is_allowed))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(self._extracted_booking_id.booking_id, 'int')

        return {
            'booking_id': booking_id,
        }
