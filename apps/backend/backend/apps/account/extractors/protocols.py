"""
backend.apps.account.extractors.protocols
"""

import base64
import enum
from typing import Any, Dict, Union, Optional

from pydantic import EmailStr, Field, field_validator
from pydantic.dataclasses import dataclass

from backend.apps.account.types import (
    UserRoleStates,
    AuthFlow,
    SocialNetworkType,
)
from backend.apps.account.validators.models import (
    RegistrationInputModel,
    SocialNetworkRegistrationInputModel,
)
from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.base.validators.annotated_validators import (
    validate_phone_number,
    str_to_lower,
    sanitize_string,
    ToLowerCaseStr,
    ToValidPhone,
    IntToStr,
)
from backend.apps.role.role_type import RoleType


@dataclass
class ExtractedAccountIdProtocol:
    """
    Step-component output type
    """

    account_id: Optional[int] = Field(None, ge=0)


@dataclass
class ExtractedLoginProtocol:
    """
    Step-component output type
    """

    login: Union[str, Dict[str, str]]

    @field_validator('login')
    def lowercase_email_and_validate_phone(
        cls, v: Union[str, Dict[str, str]]  # noqa: B902
    ) -> str:
        """
        Email must be always lowercase. Validate phone number
        """

        if isinstance(v, str):
            if '@' in v:
                return v.lower()
            else:
                v = validate_phone_number(v)

        if isinstance(v, dict):
            v = validate_phone_number(v)

        return v


class VerificationMethodEnum(enum.Enum):
    """
    Types of the verification method value
    """

    EMAIL = 'email'
    PHONE = 'phone'


@dataclass
class ExtractedVerificationMethodProtocol:
    """
    Step-component output type
    """

    method: VerificationMethodEnum


@dataclass
class ExtractedAccountRegistrationFieldsProtocol:
    """
    Step-component output type
    """

    account_registration_fields: RegistrationInputModel


@dataclass
class ExtractedAccountUpdateFieldsProtocol:
    """
    Step-component output type
    """

    account_update_fields: Dict[str, Any]

    @field_validator('account_update_fields')
    def validate_account_update_fields(
        cls, v: Dict[str, Any]  # noqa: B902
    ) -> Dict[str, Any]:
        """
        Email must be always lowercase.
        Sanitize first and last names.
        """

        email = v.get('email')
        if email and isinstance(email, str):
            email = str_to_lower(email)
            v['email'] = email

        first_name = v.get('first_name')
        if first_name is not None:
            v['first_name'] = sanitize_string(first_name)

        last_name = v.get('last_name')
        if last_name is not None:
            v['last_name'] = sanitize_string(last_name)

        return v


@dataclass
class PhoneCodeProtocol:
    """
    Step-component output type
    """

    verification_code: str

    @field_validator('verification_code')
    def validate_verification_code(cls, v):  # noqa: B902
        """
        Ensure the code contains only digits and the length is 4.
        """

        if v.isdigit() and len(v) == 4:
            return v

        raise ValueError('Verification code must contain 4 digits.')


@dataclass(config=ArbitraryValidationConfig)
class ExtractedWebsocketsProtocol:
    """
    Step-component output type
    """

    websockets: Dict[IntToStr, set]


@dataclass(config=ArbitraryValidationConfig)
class ExtractedTokenProtocol:
    """
    Step-component output type
    """

    token: str

    @field_validator('token')
    def validate_token(cls, v):  # noqa: B902
        """
        base64 encoded result can have a '=' padding at the end (https://en.wikipedia.org/wiki/Base64).
        The padding is trimmed while the string is transporting through the browser as the
        browser can't parse the '=' sign as a part of the query parameter.
        If the length of the extracted token isn't a multiple of 4 characters, add `=` characters until it is.
        This brings the padding back to have valid base64 string.
        """

        while len(v) % 4 != 0:
            v += '='
        return base64.b64decode(v.encode()).decode()


@dataclass
class ExtractedQueryAccessTokenProtocol:
    """
    Step-component output type
    """

    token: str


@dataclass
class ExtractedTokenEmailProtocol:
    """
    Step-component output type
    """

    old_email: ToLowerCaseStr[EmailStr]
    new_email: Optional[ToLowerCaseStr[EmailStr]] = None


@dataclass
class ExtractedTokenPhoneProtocol:
    """
    Step-component output type
    """

    phone: Optional[ToValidPhone] = None


@dataclass
class ExtractedSocialNetworkProtocol:
    """
    Step-component output type
    """

    auth_flow: Optional[AuthFlow]
    network: SocialNetworkType


@dataclass
class ExtractedSocialRegistrationPayloadProtocol:
    """
    Step-component output type
    """

    registration_payload: SocialNetworkRegistrationInputModel


@dataclass
class ExtractedRefreshTokenProtocol:
    """
    Step-component output type
    """

    token: str


@dataclass
class ExtractedAccessTokenProtocol:
    """
    Step-component output type
    """

    access_token: str


@dataclass
class ExtractedAccountRoleProtocol:
    """
    Step-component output type
    """

    role_type: Optional[RoleType]
    role_state: Optional[UserRoleStates]


@dataclass
class ExtractedUserRoleStateProtocol:
    """
    Step-component output type
    """

    role_state: UserRoleStates


@dataclass
class ExtractedEmailTokenProtocol:
    """
    Step-component output type
    """

    email_token: str = Field(max_length=9)


@dataclass
class ExtractedFacebookSignedRequestProtocol:
    """
    Step-component output type
    """

    signed_request: str = Field(min_length=1)
