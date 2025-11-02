"""
backend.apps.role.models
"""

from pydantic import BaseModel, PositiveInt, ConfigDict

from backend.apps.role.role_type import RoleType


class RoleModel(BaseModel):
    """
    Role response validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    role_id: PositiveInt
    role_type: RoleType
    role_name: str
