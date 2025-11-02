"""
backend.apps.image.validators.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt, ConfigDict

from backend.apps.image.types import ImageEntityTypes


class ImageFieldsInputModel(BaseModel):
    """
    Validation model for image uploading fields
    """

    model_config = ConfigDict(use_enum_values=True)

    entity_id: Optional[PositiveInt] = None
    entity_type: Optional[ImageEntityTypes] = None
    order: Optional[int] = None
    height: Optional[PositiveInt] = None
    width: Optional[PositiveInt] = None
