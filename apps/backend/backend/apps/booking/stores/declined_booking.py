"""
backend.apps.booking.stores.declined_booking
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingCancellationFieldsProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.validators.protocols import (
    AllowedBookingDecliningProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.order.types import OrderStateTypes
from backend.reflow import Flowable
from backend.utils import exceptions


class _DeclinedBooking(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    AllowedBookingDecliningProtocol |
    BookingProtocol |
    ExtractedBookingCancellationFieldsProtocol -> (
        _DeclinedBooking
    ) -> BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/declined_booking.sql'

    # Inputs
    _allowed_declining: AllowedBookingDecliningProtocol
    _db_connected: DBConnectedProtocol
    _extracted_cancellation_fields: ExtractedBookingCancellationFieldsProtocol
    _specific_booking: BookingProtocol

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
                    'booking_id': self._specific_booking.booking.booking_id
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

        raise NotImplementedError()

    def _validate(self):
        """
        Validate step-component inputs
        """

        raise NotImplementedError()


class DeclinedBookingRequest(_DeclinedBooking):
    """
    DBConnectedProtocol |
    AllowedBookingDecliningProtocol |
    BookingProtocol |
    ExtractedBookingCancellationFieldsProtocol -> (
        DeclinedBookingRequest
    ) -> BookingProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(
            self._specific_booking.booking.booking_id, 'int'
        )
        cancellation_reason = funcs.cast(
            self._extracted_cancellation_fields.reason, 'text'
        )
        order_state = funcs.cast(OrderStateTypes.CLOSED_BY_HOST, 'orderstates')
        opted_out_as_prospect = funcs.cast(
            self._extracted_cancellation_fields.opted_out_as_prospect,
            'bool',
        )

        return {
            'booking_id': booking_id,
            'cancellation_reason': cancellation_reason,
            'order_state': order_state,
            'opted_out_as_prospect': opted_out_as_prospect,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._allowed_declining.is_declining_allowed:
            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.declining_not_allowed',
                error_text=', '.join(self._allowed_declining.denial_reasons),
                error_meta={
                    'booking_id': self._specific_booking.booking.booking_id
                },
            )


class DeclinedOfferProposal(_DeclinedBooking):
    """
    DBConnectedProtocol |
    AllowedBookingDecliningProtocol |
    BookingProtocol -> (
        DeclinedOfferProposal
    ) -> BookingProtocol
    """

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(
            self._specific_booking.booking.booking_id, 'int'
        )
        cancellation_reason = funcs.cast(
            self._extracted_cancellation_fields.reason, 'text'
        )
        order_state = funcs.cast(
            OrderStateTypes.CLOSED_BY_CUSTOMER, 'orderstates'
        )
        opted_out_as_prospect = funcs.cast(
            self._extracted_cancellation_fields.opted_out_as_prospect,
            'bool',
        )

        return {
            'booking_id': booking_id,
            'cancellation_reason': cancellation_reason,
            'order_state': order_state,
            'opted_out_as_prospect': opted_out_as_prospect,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if not self._allowed_declining.is_declining_allowed:
            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.declining_not_allowed',
                error_text=', '.join(self._allowed_declining.denial_reasons),
                error_meta={
                    'booking_id': self._specific_booking.booking.booking_id
                },
            )
