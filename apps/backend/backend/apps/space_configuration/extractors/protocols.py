"""
backend.apps.space_configuration.extractors.protocols
"""

from collections import Counter
from typing import List, Optional

from pydantic import field_validator, PositiveInt
from pydantic.dataclasses import dataclass
from pydantic_core.core_schema import FieldValidationInfo

from backend.apps.space_configuration.validators.models import (
    SpaceConfigurationInputModel,
)


@dataclass
class ExtractedSpaceConfigurationFieldsProtocol:
    """
    Step-component output type
    """

    default_configuration_id: Optional[PositiveInt]
    space_configuration_fields: List[SpaceConfigurationInputModel]

    @field_validator('space_configuration_fields')
    def valid_space_configuration_fields(
        cls,  # noqa: B902
        v: List[SpaceConfigurationInputModel],
        info: FieldValidationInfo,
    ) -> List[SpaceConfigurationInputModel]:
        """
        Validate the number of the default space configurations.
        Only one default space configuration can be set.
        """

        if 'default_configuration_id' in info.data:
            default_configuration_id = info.data['default_configuration_id']

            counter = Counter(obj.is_default for obj in v)

            if counter[True] > 1:
                raise ValueError(
                    'There can be only one default space configuration'
                )

            if default_configuration_id is None:
                # No default is stored in DB yet
                if counter[True] == 0:
                    raise ValueError(
                        'No default space configurations is specified'
                    )
            else:
                # Check that the last default configuration is not being removed
                is_default_deactivated = not all(
                    obj.is_default
                    for obj in v
                    if obj.configuration_id == default_configuration_id
                )

                if counter[True] == 0 and is_default_deactivated:
                    raise ValueError(
                        'The last default configuration can not be removed'
                    )

        return v
