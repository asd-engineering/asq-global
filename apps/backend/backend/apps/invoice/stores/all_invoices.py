"""
backend.apps.invoice.stores.all_invoices
"""

from typing import Any, Dict

from buildpg import V, funcs, Func

from backend.apps.account.models import AccountModel
from backend.apps.account.types import UserRoleStates
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingIdProtocol,
)
from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.invoice.models import InvoiceModel, FinanceModel
from backend.apps.invoice.stores.protocols import (
    InvoicesProtocol,
    FinanceHistoryProtocol,
)
from backend.apps.invoice.types import InvoiceTypes
from backend.apps.role.role_type import RoleType
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class _AllInvoices(Flowable, SQLReadingMixin):
    """
    ExtractedBookingIdProtocol |
    DBConnectedProtocol -> ( _AllInvoices ) -> InvoicesProtocol
    """

    SQL_FILE_PATH: str = 'apps/invoice/queries/all_invoices.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> InvoicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            invoice_records = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            if invoice_records is None:
                invoice_records = []
            return InvoicesProtocol(
                invoices=[
                    InvoiceModel(**invoice) for invoice in invoice_records
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raise NotImplementedError()


class AllInvoicesByBookingId(_AllInvoices):
    """
    ExtractedBookingIdProtocol |
    DBConnectedProtocol -> ( AllInvoicesByBookingId ) -> InvoicesProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_booking_id: ExtractedBookingIdProtocol

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        timezone = funcs.cast(settings.DEFAULT_TIMEZONE, 'text')

        account: AccountModel = self._request.get('account')
        account_id = account.account_id
        booking_id = self._extracted_booking_id.booking_id
        account_state = account.account_state
        if account_state == UserRoleStates.VENDOR:
            # Current user is vendor, show payouts and invoices owned by the vendor
            where_clause = funcs.AND(
                funcs.OR(
                    V('o.booking_id') == booking_id,
                    V('o.booking_id')
                    == Func('get_original_booking_id', booking_id),
                ),
                V('a.account_id') == account_id,
                V('r.role_type') == RoleType.OWNER.value,
                funcs.OR(
                    funcs.AND(
                        V('b.is_afterpay_requested').is_(V('true')),
                        funcs.OR(
                            V('i.invoice_type') == InvoiceTypes.INVOICE.value,
                            V('i.invoice_type')
                            == InvoiceTypes.PROOF_OF_PAYMENT.value,
                            V('i.invoice_type') == InvoiceTypes.PAYOUT.value,
                        ),
                    ),
                    funcs.AND(
                        V('b.is_afterpay_requested').is_(V('false')),
                        V('i.invoice_type') == InvoiceTypes.PAYOUT.value,
                    ),
                ),
            )
        else:
            # Current user is a customer or payer, filter out payouts
            # and return only invoices for the orders owned by the customer and payer (post payments excluded)
            where_clause = funcs.AND(
                funcs.OR(
                    V('o.booking_id') == booking_id,
                    V('o.booking_id')
                    == Func('get_original_booking_id', booking_id),
                ),
                V('i.invoice_type') != InvoiceTypes.PAYOUT.value,
                V('rba.account_id') == account_id,
                V('b.is_afterpay_requested').is_(V('false')),
            )

        return {
            'timezone': timezone,
            'where': where_clause,
        }


class FinanceHistory(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> (
        FinanceHistory
    ) -> FinanceHistoryProtocol
    """

    SQL_FILE_PATH: str = ''

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> FinanceHistoryProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            records = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return FinanceHistoryProtocol(
                finance_history=[FinanceModel(**record) for record in records]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        self.SQL_FILE_PATH = 'apps/invoice/queries/vendor_finance_history.sql'

        account: AccountModel = self._request.get('account')
        account_id = funcs.cast(account.account_id, 'int')
        organisation_id = account.organisation_id

        if account.account_state == UserRoleStates.BOOKER:
            self.SQL_FILE_PATH = (
                'apps/invoice/queries/customer_finance_history.sql'
            )

        organisation_id = funcs.cast(organisation_id, 'int')

        return {
            'account_id': account_id,
            'organisation_id': organisation_id,
        }
