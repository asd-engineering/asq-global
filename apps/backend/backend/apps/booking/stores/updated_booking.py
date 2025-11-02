"""
backend.apps.booking.stores.updated_booking
"""

from typing import Any, Dict

from buildpg import funcs, Values

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
    ExtractedBookingMeetingFieldsProtocol,
)
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingUpdateFieldsProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingRenewalTimeProtocol
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.booking.validators.protocols import (
    AllowedDisputeOpeningProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedBooking(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingIdProtocol |
    BookingRenewalTimeProtocol |
    AllowedDisputeOpeningProtocol |
    ExtractedBookingUpdateFieldsProtocol -> ( UpdatedBooking ) ->
        BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/updated_booking.sql'

    # Inputs
    _extracted_booking_id: ExtractedBookingIdProtocol
    _extracted_fields: ExtractedBookingUpdateFieldsProtocol
    _renewal_time: BookingRenewalTimeProtocol
    _allowed_dispute_opening: AllowedDisputeOpeningProtocol
    _db_connected: DBConnectedProtocol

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
            if booking is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'booking_id': self._extracted_booking_id.booking_id
                    },
                )
            return BookingProtocol(booking=BookingModel(**booking))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        values = Values(
            is_reservation_extended=funcs.cast(
                self._renewal_time.is_reservation_extended, 'boolean'
            ),
            renewal_time=funcs.cast(self._renewal_time.renewal_time, 'int'),
            is_visible=funcs.cast(
                self._extracted_fields.booking_fields.is_visible, 'boolean'
            ),
            is_on_dispute=funcs.cast(
                self._extracted_fields.booking_fields.dispute_text is not None,
                'boolean',
            ),
        )
        booking_id = funcs.cast(self._extracted_booking_id.booking_id, 'int')

        return {
            'booking_id': booking_id,
            'values': values,
        }

    def _validate(self):
        """
        Validate step-component inputs
        """

        if (
            self._extracted_fields.booking_fields.dispute_text is not None
            and not self._allowed_dispute_opening.is_dispute_allowed
        ):
            raise exceptions.ConflictStateError(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='booking.dispute_not_allowed',
                error_text=(
                    f'Dispute for booking can not be opened. '
                    f'{", ".join(self._allowed_dispute_opening.denial_reasons)}'
                ),
                error_meta={
                    'booking_id': self._extracted_booking_id.booking_id
                },
            )


class UpdatedBookingMeeting(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingIdProtocol |
    ExtractedBookingMeetingFieldsProtocol -> ( UpdatedBookingMeeting ) ->
        BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/updated_booking_meeting.sql'

    # Inputs
    _extracted_booking_id: ExtractedBookingIdProtocol
    _extracted_meeting_fields: ExtractedBookingMeetingFieldsProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> BookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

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
            if booking is None:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={
                        'booking_id': self._extracted_booking_id.booking_id
                    },
                )
            return BookingProtocol(booking=BookingModel(**booking))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        booking_id = funcs.cast(self._extracted_booking_id.booking_id, 'int')
        meeting_name = funcs.cast(
            self._extracted_meeting_fields.booking_meeting_fields.meeting_name,
            'varchar',
        )
        meeting_description = funcs.cast(
            self._extracted_meeting_fields.booking_meeting_fields.meeting_description,
            'text',
        )
        is_afterpay_requested = funcs.cast(
            self._extracted_meeting_fields.booking_meeting_fields.is_afterpay_requested,
            'boolean',
        )
        order_meta = (
            self._extracted_meeting_fields.booking_meeting_fields.order_meta.model_dump()
            if self._extracted_meeting_fields.booking_meeting_fields.order_meta
            else {}
        )
        order_meta = funcs.cast(order_meta, 'jsonb')

        return {
            'booking_id': booking_id,
            'is_afterpay_requested': is_afterpay_requested,
            'meeting_description': meeting_description,
            'meeting_name': meeting_name,
            'order_meta': order_meta,
        }
