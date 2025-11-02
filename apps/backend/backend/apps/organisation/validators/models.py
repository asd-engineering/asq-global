"""
backend.apps.organisation.validators.models
"""

import re
from typing import Optional

from pydantic import (
    BaseModel,
    Field,
    EmailStr,
    field_validator,
    ConfigDict,
)

from backend.apps.base.validators.annotated_validators import ToLowerCaseStr
from backend.apps.organisation.types import VATTypes


class OrganisationInputModel(BaseModel):
    """
    Base validation model for the organization input data.
    """

    model_config = ConfigDict(use_enum_values=True)

    finance_email: ToLowerCaseStr[EmailStr]
    finance_place_id: Optional[str] = None
    is_finance_coc_geo: bool
    vat_number: str = Field(max_length=14)
    vat_rate: VATTypes

    @field_validator('vat_number')
    def validate_vat_number(cls, v: str) -> str:  # noqa: B902
        """
        Validate the VAT number provided by the vendor.

        VAT number always starts with two capital letters ("NL" for the Netherlands),
        followed by 9 digits, then always a capital "B" followed by two digits between "01" and "99",
        so "00" is not valid.

        Example: NL123456789B01
        Incorrect: NL123456789B00, NL123B01, NL123456789C01...

        Regex legend:
        (^[NL]{2})(\d{9})([B])(\d{1})([1-9])$  # noqa: W605
        (^[NL]{2}) - first group - exact two capital letters NL at the start of the string
        (\d{9}) - second group - 9 digits from 0 to 9  # noqa: W605
        ([B]) - third group - capital letter B
        (\d{1}) - fourth group - anu digit from 0 to 9  # noqa: W605
        ([1-9]) - fifth group - digit from 1 to 9 at the end of the string
        """

        # first remove possible spaces and whitespaces from the string
        v = v.replace(' ', '').strip()

        # check the VAT number matches the regex
        if not re.match(r'(^[NL]{2})(\d{9})([B])(\d)([1-9])$', v):
            raise ValueError("VAT number doesn't match the required format")
        return v


class PublicOrganisationInputModel(OrganisationInputModel):
    """
    Validation model for the public organization input data.
    """

    coc: str
    finance_place_id: str
    organisation_name: str = Field(max_length=100)

    @field_validator('coc')
    def validate_kvk(cls, v: str) -> str:  # noqa: B902
        """
        Must be 8 digits string
        """

        if not re.match(r'^[0-9]{8}$', v):
            raise ValueError('KvK number must be 8 digits long')

        return v


class PrivateOrganisationInputModel(OrganisationInputModel):
    """
    Validation model for the private organization input data.
    """

    place_id: str
