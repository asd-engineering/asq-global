"""
backend.apps.booking.stores.updated_booking_status
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.stores.protocols import BookingIdProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.apps.payment.mappings.protocols import (
    PaymentToBookingStatusProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedBookingStatus(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    PaymentInfoProtocol |
    PaymentToBookingStatusProtocol -> (
        UpdatedBookingStatus
    ) -> BookingIdProtocol
    """

    SQL_FILE_PATH = 'apps/booking/queries/updated_booking_status.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _payment_info_protocol: PaymentInfoProtocol
    _payment_to_booking_status: PaymentToBookingStatusProtocol

    async def output(self) -> BookingIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            updated_booking_id = await self.run_query(
                'fetchval_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'order_id': self._payment_info_protocol.order_id},
            ) from exc
        else:
            return BookingIdProtocol(booking_id=updated_booking_id)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        order_id = funcs.cast(self._payment_info_protocol.order_id, 'int')
        booking_status = funcs.cast(
            self._payment_to_booking_status.booking_status,
            'bookingstatuses',
        )

        return {
            'booking_status': booking_status,
            'order_id': order_id,
        }
