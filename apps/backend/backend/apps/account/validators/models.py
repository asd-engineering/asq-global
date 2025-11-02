"""
backend.apps.account.validators.models
"""

from typing import Optional

from pydantic import (
    BaseModel,
    EmailStr,
    ConfigDict,
    Field,
)

from backend.apps.account.models import LocaleType
from backend.apps.account.types import UserRoleStates, AuthFlow
from backend.apps.base.validators.annotated_validators import (
    SanitizedStr,
    ToLowerCaseStr,
    ToValidPhone,
)


class RegistrationInputModel(BaseModel):
    model_config = ConfigDict(extra='ignore')

    email: ToLowerCaseStr[EmailStr]
    first_name: SanitizedStr = Field(max_length=50)
    last_name: SanitizedStr = Field(max_length=50)
    phone: Optional[ToValidPhone] = None
    is_subscribed: Optional[bool] = None
    account_state: Optional[UserRoleStates] = None
    locale: Optional[LocaleType] = None


class SocialNetworkRegistrationInputModel(BaseModel):
    token: str
    account_state: Optional[UserRoleStates] = None
    locale: Optional[LocaleType] = None
    auth_flow: Optional[AuthFlow] = None


class AccountUpdateModel(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    email: Optional[ToLowerCaseStr[EmailStr]] = None
    first_name: Optional[SanitizedStr] = Field(None, max_length=50)
    last_name: Optional[SanitizedStr] = Field(None, max_length=50)
    phone: Optional[ToValidPhone] = None
    locale: Optional[LocaleType] = None
    account_state: Optional[UserRoleStates] = None
    is_subscribed: Optional[bool] = None
