"""
backend.apps.booking.stores.booking_renewal_time
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingUpdateFieldsProtocol,
)
from backend.apps.booking.stores.protocols import BookingRenewalTimeProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.db_connected import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class BookingRenewalTime(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingIdProtocol |
    ExtractedBookingUpdateFieldsProtocol |
        BookingRenewalTime
    ) -> BookingRenewalTimeProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/remaining_days.sql'

    # Inputs
    _extracted_booking_id: ExtractedBookingIdProtocol
    _extracted_booking_update_fields: ExtractedBookingUpdateFieldsProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> BookingRenewalTimeProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            self._extracted_booking_update_fields.booking_fields.extend_reservation
        ):
            sql_values = self._prepare_sql_values()

            try:
                booking = await self.run_query('fetchrow_b', **sql_values)
            except Exception as exc:
                raise exceptions.RecordReadingError(
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                ) from exc
            else:
                if booking is None:
                    raise exceptions.NotFoundError(
                        entity=self.__class__.__name__,
                        error_meta={
                            'booking_id': self._extracted_booking_id.booking_id
                        },
                    )

                minutes_before_event_start = int(
                    booking.get('minutes_before_event_start', 0)
                )
                extension_time = int(booking.get('extension_time', 0))
                can_reservation_be_extended = booking.get(
                    'can_reservation_be_extended'
                )
                if not can_reservation_be_extended:
                    return BookingRenewalTimeProtocol(
                        is_reservation_extended=False, renewal_time=0
                    )

            # if there is more than 4 days before the event start
            if minutes_before_event_start >= 5760:
                extension_time = 1440  # minutes = 1 day
            # if there is more than 3 days and 12 hours before the event start but less than 4 days
            elif 5040 <= minutes_before_event_start <= 5760:
                extension_time = 720  # minutes = 12 hours

            return BookingRenewalTimeProtocol(
                is_reservation_extended=True, renewal_time=extension_time
            )

        return BookingRenewalTimeProtocol(
            is_reservation_extended=False, renewal_time=0
        )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(self._extracted_booking_id.booking_id, 'int')

        return {
            'booking_id': booking_id,
        }
