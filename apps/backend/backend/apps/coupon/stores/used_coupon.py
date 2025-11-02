"""
backend.apps.coupon.stores.updated_coupon
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.booking.stores.protocols import (
    BookingIdProtocol,
    BookingProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.reflow import Flowable
from backend.apps.database.stores import DBConnectedProtocol
from backend.utils import exceptions


class UsedCoupon(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    BookingIdProtocol |
    BookingProtocol -> (
        UsedCoupon
    ) -> BookingIdProtocol
    """

    SQL_FILE_PATH: str = 'apps/coupon/queries/used_coupon.sql'

    # Inputs
    _booking: BookingProtocol
    _booking_id: BookingIdProtocol
    _db_connected: DBConnectedProtocol

    def is_active(self):
        """
        Check readiness of the inputs
        """

        return hasattr(self, '_db_connected') and (
            hasattr(self, '_booking_id') or hasattr(self, '_booking')
        )

    async def output(self) -> BookingIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        booking_id = sql_values.pop('booking_id_raw')

        try:
            await self.run_query('execute_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'booking_id': booking_id},
            ) from exc
        else:
            return BookingIdProtocol(booking_id=booking_id)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        if hasattr(self, '_booking_id'):
            booking_id_raw = self._booking_id.booking_id
        else:
            booking_id_raw = self._booking.booking.booking_id
        booking_id = funcs.cast(booking_id_raw, 'int')

        return {
            'booking_id': booking_id,
            'booking_id_raw': booking_id_raw,
        }
