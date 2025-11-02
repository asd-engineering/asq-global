"""
backend.apps.order.stores.updated_order_status
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.order.models import OrderModel
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.order.types import OrderStatusTypes
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.apps.payment.mappings.protocols import (
    PaymentToOrderStatusProtocol,
)
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedOrderStatus(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    PaymentInfoProtocol |
    PaymentToOrderStatusProtocol -> (
        UpdatedOrderStatus
    ) -> OrderProtocol
    """

    SQL_FILE_PATH = 'apps/order/queries/updated_order_status.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _payment_info: PaymentInfoProtocol
    _payment_to_order_status: PaymentToOrderStatusProtocol

    async def output(self) -> OrderProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            updated_order = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordUpdatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'order_id': self._payment_info.order_id,
                    'mapped_order_status': self._payment_to_order_status.order_status,
                    'mapped_order_state': self._payment_to_order_status.order_state,
                },
            ) from exc
        else:
            return OrderProtocol(order=OrderModel(**updated_order))

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        order_id = funcs.cast(self._payment_info.order_id, 'int')
        order_state = funcs.cast(
            self._payment_to_order_status.order_state, 'orderstates'
        )
        order_status = funcs.cast(
            self._payment_to_order_status.order_status, 'orderstatuses'
        )
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')
        total_paid = (
            self._payment_info.total_paid
            if self._payment_to_order_status.order_status
            == OrderStatusTypes.PAID
            and not self._payment_info.is_refund
            else 0.0
        )
        total_paid = funcs.cast(total_paid, 'numeric')

        return {
            'order_id': order_id,
            'order_state': order_state,
            'order_status': order_status,
            'timezone': timezone,
            'total_paid': total_paid,
        }
