"""
backend.apps.payment.extractors.protocols
"""

from pydantic.dataclasses import dataclass

from backend.apps.payment.validators.models import PaymentFields


@dataclass
class ExtractedPaymentFieldsProtocol:
    """
    Step-component output type
    """

    payment_fields: PaymentFields


@dataclass
class ExtractedPaymentTokenProtocol:
    """
    Step-component output type
    """

    token: str
