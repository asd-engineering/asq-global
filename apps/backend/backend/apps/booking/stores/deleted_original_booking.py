"""
backend.apps.booking.stores.deleted_original_booking
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import (
    BookingProtocol,
    OriginalBookingProtocol,
)
from backend.apps.booking.validators.protocols import RefundBookingProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class DeletedOriginalBooking(Flowable, SQLReadingMixin):
    """
    BookingProtocol |
    DBConnectedProtocol |
    RefundBookingProtocol -> (
        DeletedOriginalBooking
    ) -> OriginalBookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/deleted_original_booking.sql'

    # Inputs
    _booking: BookingProtocol
    _db_connected: DBConnectedProtocol
    _refund_booking: RefundBookingProtocol

    async def output(self) -> OriginalBookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._booking.booking or not self._booking.booking.booking_id:
            return OriginalBookingProtocol(booking=self._booking.booking)

        sql_values = self._prepare_sql_values()

        try:
            modified_original_booking = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'booking_id': self._booking.booking.booking_id,
                },
            ) from exc
        else:
            return OriginalBookingProtocol(
                booking=BookingModel(**modified_original_booking)
                if modified_original_booking
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        refund_id = (
            self._refund_booking.refund_id
            if self._refund_booking.is_refund_finished
            else None
        )
        booking_id = funcs.cast(self._booking.booking.booking_id, 'int')
        refund_id = funcs.cast(refund_id, 'varchar')
        refunded_total = funcs.cast(
            self._refund_booking.refunded_total, 'numeric'
        )

        return {
            'booking_id': booking_id,
            'refund_id': refund_id,
            'refunded_total': refunded_total,
        }


class CancelledOriginalBooking(Flowable, SQLReadingMixin):
    """
    PaymentInfoProtocol |
    DBConnectedProtocol -> (
        CancelledOriginalBooking
    ) -> OriginalBookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/cancelled_original_booking.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _payment_info: PaymentInfoProtocol

    async def output(self) -> OriginalBookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            self._payment_info.payment_status != 'paid'
            or self._payment_info.is_refund
        ):
            # do not cancel original booking if payment is not successful or the payment is a refund
            return OriginalBookingProtocol(booking=None)

        sql_values = self._prepare_sql_values()

        try:
            cancelled_original_booking = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'booking_id': self._payment_info.booking_id,
                },
            ) from exc
        else:
            return OriginalBookingProtocol(
                booking=BookingModel(**cancelled_original_booking)
                if cancelled_original_booking
                else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(self._payment_info.booking_id, 'int')

        return {
            'booking_id': booking_id,
        }
