"""
backend.apps.order_item.stores.updated_order_item_status
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.order_item.models import OrderItemModel
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.apps.payment.mappings.protocols import (
    PaymentToOrderItemStatusProtocol,
)
from backend.apps.order_item.stores.protocols import OrderItemsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedOrderItemStatus(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    PaymentInfoProtocol |
    PaymentToOrderItemStatusProtocol -> (
        UpdatedOrderItemStatus
    ) -> OrderItemsProtocol
    """

    SQL_FILE_PATH = 'apps/order_item/queries/updated_order_item_status.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _payment_info_protocol: PaymentInfoProtocol
    _payment_to_order_item_status: PaymentToOrderItemStatusProtocol

    async def output(self) -> OrderItemsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            updated_order_items = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'order_id': self._payment_info_protocol.order_id,
                    'order_item_status': self._payment_to_order_item_status.order_item_status,
                },
            ) from exc
        else:
            return OrderItemsProtocol(
                order_items=[
                    OrderItemModel(**order_item)
                    for order_item in updated_order_items
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        order_id = funcs.cast(self._payment_info_protocol.order_id, 'int')
        order_item_status = funcs.cast(
            self._payment_to_order_item_status.order_item_status,
            'orderitemstatuses',
        )

        return {
            'order_id': order_id,
            'order_item_status': order_item_status,
        }
