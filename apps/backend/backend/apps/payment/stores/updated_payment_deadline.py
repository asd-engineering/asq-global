"""
backend.apps.payment.stores.updated_payment_deadline
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.order.stores.protocols import OrderProtocol
from backend.apps.payment.stores.protocols import PaymentLinkProtocol
from backend.apps.payment.stores.protocols import (
    UpdatedPaymentDeadlineProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class UpdatedPaymentDeadline(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    OrderProtocol |
    PaymentLinkProtocol -> (
        UpdatedPaymentDeadline
    ) -> UpdatedPaymentDeadlineProtocol
    """

    SQL_FILE_PATH = 'apps/payment/queries/updated_payment_deadline.sql'

    # Inputs
    _created_payment_link: PaymentLinkProtocol
    _db_connected: DBConnectedProtocol
    _specific_order: OrderProtocol

    async def output(self) -> UpdatedPaymentDeadlineProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        if self._created_payment_link.is_created:
            try:
                result = await self.run_query('fetchrow_b', **sql_values)
            except Exception as exc:
                raise exceptions.RecordUpdatingError(
                    entity=self.__class__.__name__,
                    error_text=str(exc),
                    error_meta={
                        'order_id': self._specific_order.order.order_id,
                        'payment_id': self._created_payment_link.payment_id,
                    },
                ) from exc
            else:
                if result is None:
                    raise exceptions.NotFoundError(
                        entity=self.__class__.__name__,
                        error_meta={
                            'order_id': self._specific_order.order.order_id
                        },
                    )

        return UpdatedPaymentDeadlineProtocol(is_updated=True)

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        link = funcs.cast(self._created_payment_link.link, 'varchar')
        order_id = funcs.cast(self._specific_order.order.order_id, 'int')
        payment_id = funcs.cast(self._created_payment_link.payment_id, 'text')
        ts_payment_expiration_dl = funcs.cast(
            self._created_payment_link.expiration_date, 'timestamptz'
        )

        return {
            'link': link,
            'order_id': order_id,
            'payment_id': payment_id,
            'ts_payment_expiration_dl': ts_payment_expiration_dl,
        }
