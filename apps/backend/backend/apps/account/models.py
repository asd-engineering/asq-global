"""
backend.apps.account.models
"""

from typing import Dict, Any, Optional, Union

from pydantic import (
    BaseModel,
    Field,
    PositiveInt,
    ConfigDict,
    constr,
)

from backend.apps.account.types import (
    UserRoleStates,
    LocaleType,
    UserEventPermissionType,
)
from backend.apps.base.validators.annotated_validators import UUIDToStr
from backend.apps.role.role_type import RoleType


class AccountModel(BaseModel):
    """
    Pydantic validation model for Account
    """

    model_config = ConfigDict(use_enum_values=True)

    account_id: PositiveInt
    email: constr(to_lower=True)
    first_name: str = Field(..., max_length=50)
    last_name: str = Field(..., max_length=50)
    phone: Optional[Union[str, Dict[str, str]]] = None
    is_subscribed: bool
    locale: LocaleType
    social_networks: Optional[Dict[str, Any]] = None
    email_verified: bool
    phone_verified: bool
    is_pending_update: bool
    role_type: Optional[RoleType] = None
    organisation_id: Optional[PositiveInt] = None
    organisation_name: Optional[str] = None
    account_state: Optional[UserRoleStates] = None
    avatar_image: Optional[str] = None
    chat_token: Optional[str] = None
    chat_user_id: Optional[UUIDToStr] = None
    is_created: Optional[bool] = None
    is_admin: bool = False
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    event_permissions: Optional[Dict[UserEventPermissionType, bool]] = None
