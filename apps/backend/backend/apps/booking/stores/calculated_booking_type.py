"""
backend.apps.booking.stores.calculated_booking_type
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingFieldsProtocol,
    ExtractedBookingEditModeProtocol,
)
from backend.apps.booking.stores.protocols import (
    BookingTypeProtocol,
)
from backend.apps.booking.types import BookingTypes, BookingStatusTypes
from backend.apps.coupon.stores.protocols import CouponProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.types import SpaceBookingTypes
from backend.reflow import Flowable
from backend.utils import exceptions


class CalculatedBookingType(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedBookingEditModeProtocol |
    ExtractedBookingFieldsProtocol |
    CouponProtocol -> (
        CalculatedBookingType
    ) -> BookingTypeProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/calculated_booking_type.sql'

    # Inputs
    _coupon: CouponProtocol
    _db_connected: DBConnectedProtocol
    _extracted_booking_edit_mode: ExtractedBookingEditModeProtocol
    _extracted_booking_fields: ExtractedBookingFieldsProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol

    async def output(self) -> BookingTypeProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            details = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'space_id': self._extracted_space_id.space_id},
            ) from exc
        else:
            original_booking_status = details.get('original_booking_status')
            original_booking_type = details.get('original_booking_type')
            space_booking_type = details.get('space_booking_type')
            booking_type = BookingTypes.DIRECT
            coupon_id = (
                self._coupon.coupon.coupon_id if self._coupon.coupon else None
            )

            if (
                space_booking_type == SpaceBookingTypes.MANUAL.value
                or (
                    self._extracted_booking_fields.booking_fields.is_pending_for_discount
                    and not coupon_id
                )
                or (
                    original_booking_status is not None
                    and original_booking_type is not None
                    and not (
                        original_booking_status
                        in (
                            BookingStatusTypes.PENDING.value,
                            BookingStatusTypes.CANCELLED.value,
                        )
                        and original_booking_type == BookingTypes.DIRECT.value
                    )
                )
            ):
                booking_type = BookingTypes.REQUEST

            is_offer = False  # disabled for now until we have a proper offering system
            if is_offer:
                booking_type = BookingTypes.OFFER

            return BookingTypeProtocol(booking_type=booking_type)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        origin_id = funcs.cast(
            self._extracted_booking_edit_mode.booking_edit_mode.booking_id
            if self._extracted_booking_edit_mode.booking_edit_mode
            else None,
            'int',
        )
        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')

        return {
            'origin_id': origin_id,
            'space_id': space_id,
        }
