"""
backend.apps.booking.stores.specific_booking
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingHashProtocol,
    ExtractedBookingIdProtocol,
)
from backend.apps.booking.models import BookingModel
from backend.apps.booking.stores.protocols import (
    BookingProtocol,
    BookingIdProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class SpecificBooking(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingIdProtocol -> (
    BookingIdProtocol -> (
        SpecificBooking
    ) -> BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/specific_booking.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol
    _booking_id: BookingIdProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return hasattr(self, '_db_connected') and (
            hasattr(self, '_extracted_booking_id')
            or hasattr(self, '_booking_id')
        )

    async def output(self) -> BookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if hasattr(self, '_extracted_booking_id'):
            booking_id = self._extracted_booking_id.booking_id
        else:
            booking_id = self._booking_id.booking_id
        if not booking_id:
            return BookingProtocol(booking=None)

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
                    error_meta={'booking_id': booking_id},
                )
            return BookingProtocol(booking=BookingModel(**booking))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        if hasattr(self, '_extracted_booking_id'):
            booking_id = self._extracted_booking_id.booking_id
        else:
            booking_id = self._booking_id.booking_id

        where_clause = funcs.AND(
            V('b.booking_id') == funcs.cast(booking_id, 'int'),
            V('b.is_deleted').is_not(V('true')),
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'timezone': timezone,
            'where': where_clause,
        }


class SpecificBookingByHash(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedBookingHashProtocol -> (
        SpecificBookingByHash
    ) -> BookingProtocol
    """

    SQL_FILE_PATH: str = 'apps/booking/queries/specific_booking_by_hash.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _booking_hash: ExtractedBookingHashProtocol

    async def output(self) -> BookingProtocol:
        """
        Producing strongly typed output for other step-components
        """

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
                        'booking_hash': self._booking_hash.booking_hash
                    },
                )
            return BookingProtocol(booking=BookingModel(**booking))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = funcs.AND(
            V('b.booking_hash')
            == funcs.cast(self._booking_hash.booking_hash, 'varchar'),
            V('b.is_deleted').is_not(V('true')),
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'timezone': timezone,
            'where': where_clause,
        }
