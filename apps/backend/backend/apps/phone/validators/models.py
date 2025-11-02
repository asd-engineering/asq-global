"""
backend.apps.phone.validators.models
"""

import phonenumbers
from pydantic import BaseModel, field_validator, constr
from pydantic_core.core_schema import FieldValidationInfo

from backend.apps.account.types import PhoneUsageType


# https://github.com/daviddrysdale/python-phonenumbers/blob/
# edd3c491dc3fe222cc7f03e2789e8dce24fe7936/python/phonenumbers/phonenumberutil.py#L3149
phone_error_types = (
    'INVALID_COUNTRY_CODE',  # 0
    'NOT_A_NUMBER',  # 1
    'TOO_SHORT_AFTER_IDD',  # 2
    'TOO_SHORT_NSN',  # 3
    'TOO_LONG',  # 4
    'NOT_A_VALID_NUMBER',  # 5
    'NOT_A_MOBILE_NUMBER',  # 6
    'INVALID_REGION_CODE',  # 7
)


class PhoneNumberRequest(BaseModel):
    formatted_number: constr(
        min_length=4, max_length=20, strip_whitespace=True
    )
    region_code: constr(
        min_length=2, max_length=2, strip_whitespace=True
    )  # country_code is +31, region is NL
    phone_usage_type: PhoneUsageType = PhoneUsageType.GENERAL

    @field_validator('region_code')
    def validate_region_code(
        cls, v: str, info: FieldValidationInfo  # noqa: B902
    ) -> str:
        """
        Validate region code
        """

        try:
            if v == 'ZZ' and 'formatted_number' in info.data:
                pn = phonenumbers.parse(info.data['formatted_number'])
                from phonenumbers import region_code_for_country_code

                v = region_code_for_country_code(pn.country_code)

            if v in phonenumbers.SUPPORTED_SHORT_REGIONS:
                return v
            else:
                raise ValueError
        except Exception as exc:
            raise ValueError(
                f'This region code is not supported: {phone_error_types[7]}'
            ) from exc
