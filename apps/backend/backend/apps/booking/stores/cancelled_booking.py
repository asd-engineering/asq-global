"""
backend.apps.booking.stores.cancelled_booking
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingCancellationFieldsProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.validators.protocols import (
    AllowedCancellationProtocol,
    RefundBookingProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class CancelledBooking(Flowable, SQLReadingMixin):
    """
    AllowedCancellationProtocol |
    BookingProtocol |
    DBConnectedProtocol |
    ExtractedBookingCancellationFieldsProtocol |
    RefundBookingProtocol -> (
        CancelledBooking
    ) -> BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/cancelled_booking.sql'

    # Inputs
    _allowed_cancellation: AllowedCancellationProtocol
    _booking: BookingProtocol
    _db_connected: DBConnectedProtocol
    _extracted_cancellation_fields: ExtractedBookingCancellationFieldsProtocol
    _refund_booking: RefundBookingProtocol

    async def output(self) -> BookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        self._validate()
        sql_values = self._prepare_sql_values()

        try:
            cancelled_booking = await self.run_query(
                'fetchrow_b', **sql_values
            )
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'booking_id': self._booking.booking.booking_id},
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

        refund_id = (
            self._refund_booking.refund_id
            if self._refund_booking.is_refund_finished
            else None
        )
        account: AccountModel = self._request.get('account')

        booking_id = funcs.cast(self._booking.booking.booking_id, 'int')
        cancellation_reason = funcs.cast(
            self._extracted_cancellation_fields.reason, 'text'
        )
        refund_id = funcs.cast(refund_id, 'varchar')
        refunded_total = funcs.cast(
            self._refund_booking.refunded_total, 'numeric'
        )
        account_id = funcs.cast(account.account_id, 'int')
        has_only_booking_updates_deleted = funcs.cast(
            self._extracted_cancellation_fields.only_updates, 'bool'
        )

        return {
            'account_id': account_id,
            'booking_id': booking_id,
            'cancellation_reason': cancellation_reason,
            'has_only_booking_updates_deleted': has_only_booking_updates_deleted,
            'refund_id': refund_id,
            'refunded_total': refunded_total,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        account: AccountModel = self._request.get('account')
        if not self._allowed_cancellation.is_cancellation_allowed:
            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.cancellation_not_allowed',
                error_text=', '.join(
                    self._allowed_cancellation.denial_reasons
                ),
                error_meta={
                    'booking_id': self._booking.booking.booking_id,
                    'account_id': account.account_id,
                },
            )
