"""
backend.apps.geo.stores.protocols
"""

from typing import Any, Dict, Optional, List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.geo.models import GeoModel
from backend.apps.geo.types import PlacesStatusType


@dataclass(config=ArbitraryValidationConfig)
class GeoProtocol:
    """
    Step-component output type
    """

    geo: GeoModel


@dataclass(config=ArbitraryValidationConfig)
class SavedPlaceProtocol:
    """
    Step-component output type
    """

    place_geo: Optional[GeoModel]
    is_saved: bool
    raw_data: Dict[str, Any]


@dataclass(config=ArbitraryValidationConfig)
class SavedFinancePlaceProtocol:
    """
    Step-component output type
    """

    finance_place_geo: Optional[GeoModel]
    is_saved: bool
    raw_data: Dict[str, Any]


@dataclass
class FetchedPlacesInfoProtocol:
    """
    Step-component output type
    """

    place_info: Dict[str, Any]
    finance_place_info: Dict[str, Any]


@dataclass
class SuggestedPlacesProtocol:
    """
    Step-component output type
    """

    suggested_places: List[Dict[str, Any]]
    status: PlacesStatusType


@dataclass
class FetchedGeocodeProtocol:
    """
    Step-component output type
    """

    geocode: List[Dict[str, Any]]
