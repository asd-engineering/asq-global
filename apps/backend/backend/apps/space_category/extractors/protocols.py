"""
backend.apps.space_category.extractors.protocols
"""

from typing import Any, Dict, List

from pydantic.dataclasses import dataclass


@dataclass
class ExtractedSpaceCategoriesFieldsProtocol:
    """
    Step-component output data type
    """

    space_category_fields: List[Dict[str, Any]]
