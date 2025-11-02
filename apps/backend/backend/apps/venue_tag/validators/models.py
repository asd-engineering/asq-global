"""
backend.apps.venue_tag.validators.models
"""

from typing import Optional

from pydantic import BaseModel, Field

from backend.apps.base.validators.annotated_validators import (
    SanitizedStr,
    ToTitleStr,
)


class TagFieldsModel(BaseModel):
    """
    New venue tag fields pydantic validation model
    """

    tag_name_nl: Optional[ToTitleStr[SanitizedStr]] = Field(
        None, max_length=50
    )
    tag_name_en: Optional[ToTitleStr[SanitizedStr]] = Field(
        None, max_length=50
    )
    tag_importance: Optional[int] = None
