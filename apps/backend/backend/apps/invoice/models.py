"""
backend.apps.invoice.models
"""

from typing import Optional

from pydantic import (
    BaseModel,
    PositiveInt,
    ConfigDict,
)

from backend.apps.base.validators.annotated_validators import DatetimeToStr
from backend.apps.invoice.types import InvoiceTypes, PayoutStatus


class InvoiceModel(BaseModel):
    """
    Pydantic validation model for Invoice.
    """

    model_config = ConfigDict(use_enum_values=True)

    invoice_year: PositiveInt
    invoice_month: PositiveInt
    invoice_number: PositiveInt
    invoice_id: str
    invoice_type: InvoiceTypes
    order_id: PositiveInt
    payout_status: Optional[PayoutStatus] = None
    ts_created: DatetimeToStr


class FinanceModel(BaseModel):
    """
    FinanceModel model
    """

    model_config = ConfigDict(use_enum_values=True)

    payout_id: Optional[PositiveInt] = None
    payout_amount: float
    invoice_id: str
    payout_status: PayoutStatus
    booking_id: PositiveInt
    ts_created: DatetimeToStr
    booking_start: DatetimeToStr
    booking_end: DatetimeToStr
    first_name: str  # Booker first name
    last_name: str  # Booker last name
    invoice_type: InvoiceTypes
