"""
backend.apps.coc.extractors.protocols
"""

import re

from pydantic import field_validator
from pydantic.dataclasses import dataclass

from backend.apps.base.validators.annotated_validators import (
    IntToStr,
)


@dataclass
class ExtractedKvkIdProtocol:
    """
    Step-component output type
    """

    kvk_id: IntToStr

    @field_validator('kvk_id')
    def validate_kvk(cls, v: str) -> str:  # noqa: B902
        """
        Must be 8 digits string
        """

        if not re.match(r'^[0-9]{8}$', v):
            raise ValueError('KvK number must be 8 digits long')

        return v


@dataclass
class ExtractedCompanyNameProtocol:
    """
    Step-component output type
    """

    company_name: str
