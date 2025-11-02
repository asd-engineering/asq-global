"""
backend.apps.phone.models
"""

from pydantic import BaseModel

from backend.apps.base.validators.annotated_validators import ToValidPhone


class PhoneInput(BaseModel):
    """
    Pydantic validation model for phone numbers
    """

    phone: ToValidPhone
