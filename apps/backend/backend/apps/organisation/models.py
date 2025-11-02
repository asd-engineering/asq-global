"""
backend.apps.organisation.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt, EmailStr, ConfigDict

from backend.apps.base.validators.annotated_validators import IntToStr
from backend.apps.organisation.types import OrganisationTypes


class OrganisationModel(BaseModel):
    """
    Organisation pydantic validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    organisation_id: PositiveInt
    organisation_type: OrganisationTypes
    organisation_name: Optional[str] = None
    coc: Optional[IntToStr] = None
    coc_geo_id: Optional[PositiveInt] = None
    place_id: Optional[str] = None
    address: Optional[str] = None
    vat_number: Optional[str] = None
    vat_rate: Optional[int] = None
    is_finance_coc_geo: bool
    finance_geo_id: Optional[PositiveInt] = None
    finance_address: Optional[str] = None
    finance_place_id: Optional[str] = None
    finance_email: EmailStr
    service_fee: float
    account_id: Optional[PositiveInt] = None
    is_update_allowed: Optional[bool] = None
    organisation_rating: Optional[int] = None
