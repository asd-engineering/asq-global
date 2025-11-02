"""
backend.apps.search.extractors.protocols
"""

from typing import Optional

from pydantic.dataclasses import dataclass

from backend.apps.search.validators.models import (
    FiltersModel,
    SearchLocationModel,
)


@dataclass
class ExtractedFiltersProtocol:
    """
    Step-component output data type
    """

    filters: FiltersModel


@dataclass
class ExtractedSearchLocationProtocol:
    """
    Step-component output data type
    """

    location_filter: Optional[SearchLocationModel]
