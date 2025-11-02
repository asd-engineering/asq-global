"""
backend.apps.invoice.stores.protocols
"""

from typing import List, Optional, Any, Dict

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.invoice.models import InvoiceModel, FinanceModel


@dataclass(config=ArbitraryValidationConfig)
class InvoiceProtocol:
    """
    Step-component output data type
    """

    invoice: Optional[InvoiceModel]


@dataclass(config=ArbitraryValidationConfig)
class InvoicesProtocol:
    """
    Step-component output data type
    """

    invoices: List[InvoiceModel]


@dataclass(config=ArbitraryValidationConfig)
class DocumentSendingProtocol:
    """
    Step-component output data type
    """

    is_invoice_sent: bool
    recipients: List[str]
    payload: Dict[str, Any]


@dataclass(config=ArbitraryValidationConfig)
class FinanceHistoryProtocol:
    """
    Step-component output data type
    """

    finance_history: List[FinanceModel]
