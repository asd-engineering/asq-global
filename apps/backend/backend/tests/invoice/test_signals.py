"""
backend.tests.invoice.test_signals
"""

from datetime import datetime

import pytest

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.invoice.models import InvoiceModel, FinanceModel
from backend.apps.invoice.signals.booking_financial_history_listed import (
    BookingFinancialHistoryListed,
)
from backend.apps.invoice.signals.sent import InvoiceSent
from backend.apps.invoice.signals.user_financial_history_listed import (
    UserFinancialHistoryListed,
)
from backend.apps.invoice.stores.protocols import (
    InvoicesProtocol,
    FinanceHistoryProtocol,
    DocumentSendingProtocol,
)
from backend.apps.invoice.types import InvoiceTypes, PayoutStatus


@pytest.mark.asyncio
class TestSignals:
    _finance_history_record = {
        'payout_id': 70,
        'payout_amount': 1,
        'invoice_id': '1',
        'payout_status': 'COMPLETED',
        'booking_id': 35,
        'ts_created': datetime.now(),
        'first_name': '6d9c547c',
        'last_name': '606a7694467',
        'booking_start': datetime.now(),
        'booking_end': datetime.now(),
        'invoice_type': 'PAYOUT',
    }
    _invoice_records = [
        {
            'invoice_year': 2020,
            'invoice_month': 7,
            'invoice_number': 1,
            'invoice_id': '2020-7/1',
            'invoice_type': InvoiceTypes.INVOICE.value,
            'order_id': 1,
            'ts_created': datetime.now(),
        },
        {
            'invoice_year': 2020,
            'invoice_month': 7,
            'invoice_number': 2,
            'invoice_id': '2020-7/2',
            'invoice_type': InvoiceTypes.PAYOUT.value,
            'order_id': 1,
            'payout_status': PayoutStatus.COMPLETED,
            'ts_created': datetime.now(),
        },
        {
            'invoice_year': 2020,
            'invoice_month': 7,
            'invoice_number': 2,
            'invoice_id': '2020-7/2',
            'invoice_type': InvoiceTypes.PAYOUT.value,
            'order_id': 1,
            'payout_status': PayoutStatus.FAILED,
            'ts_created': datetime.now(),
        },
    ]

    def _get_all_invoices_protocol(self):
        return InvoicesProtocol(
            invoices=[
                InvoiceModel(**invoice) for invoice in self._invoice_records
            ]
        )

    def _get_all_finance_history(self):
        return FinanceHistoryProtocol(
            finance_history=[FinanceModel(**self._finance_history_record)]
        )

    @staticmethod
    def _get_invoice_sending_protocol():
        return DocumentSendingProtocol(
            is_invoice_sent=True, recipients=['person_1@asq.global'], payload={}
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                BookingFinancialHistoryListed,
                '_get_all_invoices_protocol',
                GraphOutroProtocol,
            ),
            (
                UserFinancialHistoryListed,
                '_get_all_finance_history',
                GraphOutroProtocol,
            ),
            (
                InvoiceSent,
                '_get_invoice_sending_protocol',
                GraphOutroProtocol,
            ),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()
        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert result.is_ready
