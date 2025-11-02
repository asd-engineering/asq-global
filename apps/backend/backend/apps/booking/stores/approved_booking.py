"""
backend.apps.booking.stores.approved_booking
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import BookingProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.main import settings

from backend.reflow import Flowable
from backend.apps.database.stores import DBConnectedProtocol
from backend.utils import exceptions


class ApprovedBooking(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    BookingProtocol |
    OrderProtocol |
    SpaceProtocol -> (
        ApprovedBooking
    ) -> BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/approved_booking.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _specific_booking: BookingProtocol
    _specific_order: OrderProtocol
    _specific_space: SpaceProtocol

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
                    'booking_id': self._specific_booking.booking.booking_id
                },
            ) from exc
        else:
            if booking is None:
                raise exceptions.RecordUpdatingError(
                    entity=self.__class__.__name__,
                    error_text='Booking can not be approved',
                    error_meta={
                        'booking_id': self._specific_booking.booking.booking_id
                    },
                )
            return BookingProtocol(booking=BookingModel(**booking))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        is_booking_free = bool(
            self._specific_booking.booking.booking_meta
            and self._specific_booking.booking.booking_meta.coupon
            and self._specific_booking.booking.booking_meta.coupon.discount_percentage
            == 100
            and self._specific_order.order.order_total == 0
        )
        booking_id = funcs.cast(
            self._specific_booking.booking.booking_id, 'int'
        )
        reservation_time = funcs.cast(settings.RESERVATION_DEFAULT_TIME, 'int')
        is_booking_free = funcs.cast(is_booking_free, 'boolean')
        space_id = funcs.cast(self._specific_space.space.space_id, 'int')
        is_prospect = funcs.cast(
            self._specific_space.space.is_prospect, 'boolean'
        )
        service_fee = funcs.cast(settings.DEFAULT_SERVICE_FEE_RATE, 'int')
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'booking_id': booking_id,
            'is_booking_free': is_booking_free,
            'is_prospect': is_prospect,
            'reservation_time': reservation_time,
            'service_fee': service_fee,
            'space_id': space_id,
            'timezone': timezone,
        }
