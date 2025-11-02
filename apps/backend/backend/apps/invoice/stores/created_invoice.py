"""
backend.apps.invoice.stores.created_invoice
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from buildpg import funcs

from backend.apps.booking.validators.protocols import RefundPreparationProtocol
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.invoice.models import InvoiceModel
from backend.apps.invoice.stores.protocols import InvoiceProtocol
from backend.apps.invoice.types import InvoiceTypes
from backend.apps.order.stores.protocols import OrderProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class CreatedInvoice(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    OrderProtocol |
    RefundPreparationProtocol -> ( CreatedInvoice ) -> InvoiceProtocol
    """

    SQL_FILE_PATH: str = 'apps/invoice/queries/created_invoice.sql'

    # Inputs
    _created_space_order: OrderProtocol
    _db_connected: DBConnectedProtocol
    _refund_preparation: RefundPreparationProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output.
        Invoice can be created if any of 2 conditions are met:
        - space order created;
        - refund is prepared after booking cancellation;
        """

        return hasattr(self, '_db_connected') and (
            hasattr(self, '_created_space_order')
            or hasattr(self, '_refund_preparation')
        )

    async def output(self) -> InvoiceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if hasattr(self, '_refund_preparation'):
            if not self._refund_preparation.is_refunding_allowed:
                # if no refund is allowed then no refund invoice is created
                return InvoiceProtocol(invoice=None)

        sql_values = self._prepare_sql_values()

        try:
            invoice = await self.run_query('fetchrow_b', **sql_values)
        except ForeignKeyViolationError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'order_id': sql_values.get('order_id')},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return InvoiceProtocol(
                invoice=InvoiceModel(**invoice) if invoice else None
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        invoice_type = InvoiceTypes.PROOF_OF_PAYMENT.value
        order_id = None
        if hasattr(self, '_created_space_order'):
            order_id = self._created_space_order.order.order_id
        elif hasattr(self, '_refund_preparation'):
            order_id = self._refund_preparation.refund_body.metadata[
                'order_id'
            ]
            invoice_type = (
                InvoiceTypes.PROOF_OF_PAYMENT.value
                if self._refund_preparation.is_change_request
                else InvoiceTypes.REFUND.value
            )

        invoice_type = funcs.cast(invoice_type, 'invoicetypes')
        order_id = funcs.cast(order_id, 'int')
        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        return {
            'invoice_type': invoice_type,
            'order_id': order_id,
            'timezone': timezone,
        }
