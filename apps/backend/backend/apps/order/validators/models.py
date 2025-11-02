"""
backend.apps.order.validators.models
"""

from typing import Optional

from pydantic import BaseModel, EmailStr

from backend.apps.base.validators.annotated_validators import SanitizedStr


class OrderMetaModel(BaseModel):
    """
    Order meta information validation model
    """

    organisation_name: Optional[SanitizedStr] = None
    billing_address: Optional[SanitizedStr] = None
    kvk_number: Optional[str] = None
    afterpay_description: Optional[SanitizedStr] = None
    email: Optional[EmailStr] = None
    full_name: Optional[SanitizedStr] = None
    phone: Optional[str] = None
    comment: Optional[SanitizedStr] = None
