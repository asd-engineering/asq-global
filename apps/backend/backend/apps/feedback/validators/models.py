"""
backend.apps.feedback.validators.models
"""

from typing import Optional

from pydantic import BaseModel, Field

from backend.apps.account.types import UserRoleStates
from backend.apps.base.validators.annotated_validators import SanitizedStr


class FeedbackFieldsModel(BaseModel):
    """
    New feedback fields pydantic validation model
    """

    user_name: SanitizedStr = Field(max_length=30)
    user_company_name: Optional[SanitizedStr] = Field(None, max_length=30)
    user_company_position: Optional[SanitizedStr] = Field(None, max_length=30)
    user_role: UserRoleStates
    feedback: SanitizedStr = Field(max_length=500)


class FeedbackUpdateFieldsModel(BaseModel):
    """
    Feedback update fields pydantic validation model
    """

    user_name: Optional[SanitizedStr] = Field(None, max_length=30)
    user_company_name: Optional[SanitizedStr] = Field(None, max_length=30)
    user_company_position: Optional[SanitizedStr] = Field(None, max_length=30)
    user_role: Optional[UserRoleStates] = None
    feedback: Optional[SanitizedStr] = Field(None, max_length=500)
    is_avatar_changed: bool
