"""
backend.apps.organisation.extractors.protocols
"""

from typing import Any, Dict, Optional

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass


@dataclass
class ExtractedOrganisationFieldsProtocol:
    """
    Step-component output data type
    """

    organisation_fields: Dict[str, Any]


@dataclass
class ExtractedOrganisationIdProtocol:
    """
    Step-component output data type
    """

    organisation_id: Optional[PositiveInt]
