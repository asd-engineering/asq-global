"""
backend.apps.order.stores.specific_order
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.order.extractors.protocols import ExtractedOrderIdProtocol
from backend.apps.order.models import OrderModel
from backend.apps.order.stores.protocols import OrderProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class _SpecificOrder(Flowable, SQLReadingMixin):
    """
    ExtractedBookingIdProtocol |
    DBConnectedProtocol -> ( _SpecificOrder ) -> OrderProtocol
    """

    SQL_FILE_PATH: str = 'apps/order/queries/specific_order.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> OrderProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        booking_id = sql_values.pop('booking_id', None)
        order_id = sql_values.pop('order_id', None)

        try:
            order = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if order is None:
                key = 'booking_id' if booking_id else 'order_id'
                value = booking_id or order_id
                raise exceptions.NotFoundError(
                    entity='order',
                    error_meta={key: value},
                )

        return OrderProtocol(order=OrderModel(**order))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()


class SpecificOrderByBookingId(_SpecificOrder):
    """
    ExtractedBookingIdProtocol |
    DBConnectedProtocol -> ( SpecificOrderByBookingId ) -> OrderProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')
        where_clause = V('o.booking_id') == funcs.cast(
            self._extracted_booking_id.booking_id, 'int'
        )

        return {
            'booking_id': self._extracted_booking_id.booking_id,
            'timezone': timezone,
            'where': where_clause,
        }


class SpecificOrderByOrderId(_SpecificOrder):
    """
    ExtractedOrderIdProtocol |
    DBConnectedProtocol -> ( SpecificOrderByOrderId ) -> OrderProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_order_id: ExtractedOrderIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')
        where_clause = V('o.order_id') == funcs.cast(
            self._extracted_order_id.order_id, 'int'
        )

        return {
            'order_id': self._extracted_order_id.order_id,
            'timezone': timezone,
            'where': where_clause,
        }
