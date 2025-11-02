"""
backend.apps.space_configuration.validators.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt, field_validator
from pydantic_core.core_schema import FieldValidationInfo


class SpaceConfigurationInputModel(BaseModel):
    """
    Space Configuration fields input validation model
    """

    configuration_id: PositiveInt
    is_default: bool
    configuration_price: Optional[float] = None
    min_guests: int
    max_guests: int

    @field_validator('max_guests')
    def validate_max_guests(
        cls, v: int, info: FieldValidationInfo  # noqa: B902
    ) -> int:
        """
        Validate max guests value
        """

        if v and 'min_guests' in info.data and v <= info.data['min_guests']:
            raise ValueError('Value must be greater than min_guests value')
        return v
