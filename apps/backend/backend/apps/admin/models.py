"""
backend.apps.admin.models
"""

from pydantic import BaseModel, PositiveInt, ConfigDict

from backend.apps.invoice.types import PayoutStatus


class BookingPayoutModel(BaseModel):
    """
    Booking with payout validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    booking_id: PositiveInt
    venue_name: str
    space_name: str
    iban_name: str
    amount_paid: float
    payout_amount: float
    iban_number: str
    invoice_number: str
    invoice_date: str
    payout_status: PayoutStatus
    payout_id: PositiveInt
    payout_date: str
