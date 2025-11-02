"""
backend.apps.feedback.models
"""

from typing import Optional

from pydantic import (
    BaseModel,
    PositiveInt,
    ConfigDict,
)

from backend.apps.account.types import UserRoleStates


class FeedbackModel(BaseModel):
    """
    Feedback pydantic validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    feedback_id: PositiveInt
    avatar_url: Optional[str] = None
    avatar_image_id: Optional[str] = None
    user_name: str
    user_company_name: Optional[str] = None
    user_company_position: Optional[str] = None
    user_role: UserRoleStates
    feedback: str
