"""
backend.apps.booking.stores.deleted_bookings
"""

from typing import Any, Dict

from buildpg import funcs, V

from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import (
    BookingProtocol,
    BookingsProtocol,
)
from backend.apps.booking.types import BookingStatusTypes, BookingTypes
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class DeletedBookingsOnChangeRequestCreation(Flowable, SQLReadingMixin):
    """
    BookingProtocol |
    DBConnectedProtocol -> (
        DeletedBookingsOnChangeRequestCreation
    ) -> BookingsProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/booking/queries/deleted_bookings_on_change_request_creation.sql'
    )

    # Inputs
    _booking: BookingProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> BookingsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._booking.booking or not self._booking.booking.origin_id:
            return BookingsProtocol(bookings=[])

        sql_values = self._prepare_sql_values()

        try:
            deleted_bookings = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'booking_id': self._booking.booking.booking_id,
                },
            ) from exc
        else:
            return BookingsProtocol(
                bookings=[
                    BookingModel(**booking) for booking in deleted_bookings
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        if self._booking.booking.booking_type == BookingTypes.DIRECT:
            where_clause = funcs.AND(
                funcs.OR(
                    funcs.AND(
                        V('b.origin_id')
                        == funcs.cast(self._booking.booking.origin_id, 'int'),
                        V('b.booking_id')
                        != funcs.cast(self._booking.booking.booking_id, 'int'),
                    ),
                    V('b.booking_id')
                    == funcs.cast(self._booking.booking.origin_id, 'int'),
                ),
                V('b.booking_status')
                == funcs.cast(
                    BookingStatusTypes.PENDING.value, 'bookingstatuses'
                ),
            )
        else:
            where_clause = funcs.AND(
                funcs.AND(
                    V('b.origin_id')
                    == funcs.cast(self._booking.booking.origin_id, 'int'),
                    V('b.booking_id')
                    != funcs.cast(self._booking.booking.booking_id, 'int'),
                ),
                V('b.booking_status')
                == funcs.cast(
                    BookingStatusTypes.PENDING.value, 'bookingstatuses'
                ),
            )

        return {
            'where': where_clause,
        }
