"""
backend.apps.search.stores.protocols
"""

from typing import Any, Dict, List

from pydantic.dataclasses import dataclass

from backend.apps.search.models import (
    SearchSimilaritiesModel,
)


@dataclass
class FoundLocationsProtocol:
    """
    Step-component output data type
    """

    hits: List[Dict[str, Any]]


@dataclass
class SearchHistogramProtocol:
    """
    Step-component output data type
    """

    available_filters: Dict[str, Any]
    price_histogram: Dict[str, Any]


@dataclass
class SimilaritySuggestionsProtocol:
    """
    Step-component output data type
    """

    similarities: SearchSimilaritiesModel
