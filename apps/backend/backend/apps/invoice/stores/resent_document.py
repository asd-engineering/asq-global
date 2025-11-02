"""
backend.apps.invoice.stores.resent_document
"""

from typing import Any, Dict

from buildpg import funcs

from backend.apps.account.models import AccountModel
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.invoice.extractors.protocols import (
    ExtractedInvoiceIdProtocol,
)
from backend.apps.invoice.stores.protocols import DocumentSendingProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ResentDocument(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedInvoiceIdProtocol -> ( ResentDocument ) -> DocumentSendingProtocol
    """

    SQL_FILE_PATH: str = 'apps/invoice/queries/resent_document.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_invoice_id: ExtractedInvoiceIdProtocol

    async def output(self) -> DocumentSendingProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()
        account = sql_values.pop('account')

        try:
            message_task = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'invoice_id': self._extracted_invoice_id.invoice_id,
                    'account_id': account.account_id,
                    'email': account.email,
                },
            ) from exc
        else:
            payload = message_task.get('payload', {}) if message_task else {}

            return DocumentSendingProtocol(
                is_invoice_sent=bool(message_task),
                recipients=[account.email],
                payload=payload,
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        invoice_id = funcs.cast(
            self._extracted_invoice_id.invoice_id, 'varchar'
        )
        account: AccountModel = self._request.get('account')
        account_email = account.email
        recipient_email = funcs.cast(account_email, 'varchar')

        return {
            'account': account,
            'invoice_id': invoice_id,
            'recipient_email': recipient_email,
        }
