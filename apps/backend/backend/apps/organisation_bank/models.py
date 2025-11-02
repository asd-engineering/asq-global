"""
backend.apps.organisation_bank.models
"""
from typing import Optional

from pydantic import BaseModel, PositiveInt


class OrganisationBank(BaseModel):
    """
    Organisation Bank model
    """

    organisation_bank_id: PositiveInt
    organisation_id: PositiveInt
    bank_ascription: str
    iban: str
    is_active: Optional[bool] = None
    account_type: Optional[str] = None
    is_joined_account: Optional[bool] = None
    country_name: Optional[str] = None
