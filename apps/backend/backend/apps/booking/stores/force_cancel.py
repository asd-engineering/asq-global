"""
backend.apps.booking.stores.force_cancel
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ForceCancel(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingFieldsProtocol |
    ExtractedBookingEditModeProtocol ->
        ForceCancel
    ) -> BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/force_cancel.sql'

    # Inputs
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> BookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_booking_fields.booking_fields.force_cancel:
            return BookingProtocol(booking=None)

        if self._extracted_booking_edit_mode.booking_edit_mode:
            return BookingProtocol(booking=None)

        if (
            not self._extracted_booking_fields.booking_fields.booking_id_to_cancel
        ):
            return BookingProtocol(booking=None)

        sql_values = self._prepare_sql_values()

        try:
            cancelled_booking = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta=self._extracted_booking_fields.booking_fields.model_dump(),
            ) from exc
        else:
            return BookingProtocol(
                booking=BookingModel(**cancelled_booking)
                if cancelled_booking
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(
            self._extracted_booking_fields.booking_fields.booking_id_to_cancel,
            'int',
        )

        return {
            'booking_id': booking_id,
        }
