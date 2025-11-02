"""
backend.apps.slug.extractors.protocols
"""

from pydantic.dataclasses import dataclass
from typing import Dict


@dataclass
class ExtractedSlugLevelsProtocol:
    """
    Step-component output data type
    """

    slug_fields: Dict[str, str]
