"""
backend.apps.image.models
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict

from backend.apps.image.types import ImageEntityTypes


class ImageModel(BaseModel):
    """
    Image validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    image_id: int
    entity_id: Optional[int] = None
    entity_type: Optional[ImageEntityTypes] = None
    order: Optional[int] = None
    image_url: str
