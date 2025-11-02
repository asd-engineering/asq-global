"""
backend.apps.payment.validators.models
"""

from typing import Optional

from pydantic import (
    BaseModel,
    PositiveInt,
    EmailStr,
)

from backend.apps.base.validators.annotated_validators import (
    AnyUrlToStr,
    SanitizedStr,
    ToValidPhone,
)


class PaymentFields(BaseModel):
    """
    Payment fields input validation model
    """

    booking_id: PositiveInt
    redirect_url: AnyUrlToStr


class PayerInput(BaseModel):
    """
    Vendor customer input model
    """

    full_name: SanitizedStr
    phone_number: Optional[ToValidPhone] = None
    email: EmailStr
    booking_id: PositiveInt
    organisation: Optional[SanitizedStr] = None
    address: Optional[SanitizedStr] = None
