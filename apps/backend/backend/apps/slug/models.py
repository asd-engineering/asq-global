"""
backend.apps.slug.validators.models
"""

from typing import Optional

from pydantic import (
    BaseModel,
    Field,
    ValidationError,
    field_serializer,
)


class SlugModel(BaseModel):
    """
    Pydantic validation model for slugs
    """

    space_reference: Optional[str] = None
    venue_slug: Optional[str] = None
    venue_hash: str = Field(
        min_length=8,
        max_length=8,
    )

    @field_serializer('space_reference')
    def serialize_string(self, v: Optional[str]) -> Optional[str]:
        """
        Get numerical value of the space reference
        """

        if not v:
            return v

        to_int = v.strip('#')
        if not to_int.isnumeric():
            raise ValidationError('space_reference must be a numerical value')
        return to_int
