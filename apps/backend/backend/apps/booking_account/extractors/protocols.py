"""
backend.apps.booking_account.protocols
"""

from pydantic.dataclasses import dataclass

from backend.apps.payment.validators.models import PayerInput


@dataclass
class ExtractedBookingPayerDetailsProtocol:
    """
    Step-component output type
    """

    payer_details: PayerInput
