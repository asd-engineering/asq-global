"""
backend.apps.invoice.stores.specific_invoice
"""

from typing import Any, Dict

from buildpg import V, funcs

from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.invoice.models import InvoiceModel
from backend.apps.invoice.stores.protocols import InvoiceProtocol
from backend.apps.invoice.types import InvoiceTypes
from backend.apps.payment.stores.protocols import PaymentInfoProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class _SpecificInvoice(Flowable, SQLReadingMixin):
    """
    ... |
    DBConnectedProtocol -> ( _SpecificInvoice ) -> InvoiceProtocol
    """

    SQL_FILE_PATH: str = 'apps/invoice/queries/specific_invoice.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    # States
    where_clause: str

    async def output(self) -> InvoiceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            invoice = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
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

        raise NotImplementedError()


class SpecificInvoiceByPaymentInfo(_SpecificInvoice):
    """
    PaymentInfoProtocol |
    DBConnectedProtocol -> ( SpecificInvoiceByPaymentInfo ) -> InvoiceProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol
    _payment_info: PaymentInfoProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        invoice_type = (
            InvoiceTypes.REFUND.value
            if self._payment_info.is_refund
            else InvoiceTypes.PROOF_OF_PAYMENT.value
        )
        where_clause = funcs.AND(
            V('o.order_id') == funcs.cast(self._payment_info.order_id, 'int'),
            V('i.invoice_type') == funcs.cast(invoice_type, 'invoicetypes'),
        )

        return {
            'timezone': timezone,
            'where': where_clause,
        }


class SpecificInvoiceByBookingId(_SpecificInvoice):
    """
    ExtractedBookingIdProtocol |
    DBConnectedProtocol -> ( SpecificInvoiceByBookingId ) -> InvoiceProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')
        where_clause = funcs.AND(
            V('b.booking_id')
            == funcs.cast(self._extracted_booking_id.booking_id, 'int'),
            V('i.invoice_type')
            == funcs.cast(InvoiceTypes.PROOF_OF_PAYMENT.value, 'invoicetypes'),
        )

        return {
            'timezone': timezone,
            'where': where_clause,
        }
