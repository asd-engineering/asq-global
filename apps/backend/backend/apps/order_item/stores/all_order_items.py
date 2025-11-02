"""
backend.apps.order_item.stores.all_order_items
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.order.extractors.protocols import ExtractedOrderIdProtocol
from backend.apps.order_item.models import OrderItemModel
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class _AllOrderItems(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        _AllOrderItems
    ) -> OrderItemsProtocol
    """

    SQL_FILE_PATH: str = 'apps/order_item/queries/all_order_items.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> OrderItemsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            order_items = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if not order_items:
                raise exceptions.NotFoundError(
                    entity=self.__class__.__name__,
                    error_meta={'where': sql_values.get('where')},
                )

            return OrderItemsProtocol(
                order_items=[
                    OrderItemModel(**order_item) for order_item in order_items
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()


class AllOrderItemsByBookingId(_AllOrderItems):
    """
    DBConnectedProtocol |
    ExtractedBookingIdProtocol -> ( AllOrderItemsByBookingId ) -> OrderItemsProtocol
    """

    # Inputs
    _extracted_booking_id: ExtractedBookingIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('oi.booking_id') == funcs.cast(
            self._extracted_booking_id.booking_id, 'int'
        )

        return {
            'where': where_clause,
        }

    def is_active(self) -> bool:
        """
        Check readiness of the inputs
        """

        return hasattr(self, '_extracted_booking_id') and bool(
            self._extracted_booking_id.booking_id
        )


class AllOrderItemsByOrderId(_AllOrderItems):
    """
    DBConnectedProtocol |
    ExtractedOrderIdProtocol -> ( AllOrderItemsByOrderId ) -> OrderItemsProtocol
    """

    # Inputs
    _extracted_order_id: ExtractedOrderIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        where_clause = V('oi.order_id') == funcs.cast(
            self._extracted_order_id.order_id, 'int'
        )

        return {
            'where': where_clause,
        }

    def is_active(self) -> bool:
        """
        Check readiness of the inputs
        """

        return hasattr(self, '_extracted_order_id') and bool(
            self._extracted_order_id.order_id
        )
