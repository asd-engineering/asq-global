"""
backend.apps.label.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt, Field


class LabelModel(BaseModel):
    """
    Label pydantic validation model
    """

    label_id: PositiveInt
    label_name: str = Field(max_length=100)
    description: Optional[str] = None
    domain: Optional[str] = None
