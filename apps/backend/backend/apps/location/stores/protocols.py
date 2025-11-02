"""
backend.apps.location.stores.protocols
"""

from typing import List, Optional, Dict

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.location.models import (
    LocationModel,
    LocationSeoModel,
    CityFAQModel,
    CitySEOExtraModel,
)
from backend.apps.venue.models import VenueModel


@dataclass(config=ArbitraryValidationConfig)
class SeoEntityProtocol:
    """
    Step-component output type
    """

    seo_entity: LocationModel


@dataclass(config=ArbitraryValidationConfig)
class SeoEntitiesProtocol:
    """
    Step-component output type
    """

    result: List[LocationModel]
    page: Optional[int]
    size: Optional[int]
    total_pages: int


@dataclass(config=ArbitraryValidationConfig)
class SeoCityVenuesProtocol:
    """
    Step-component output type
    """

    result: List[VenueModel]
    page: Optional[int]
    size: Optional[int]
    total_pages: int


@dataclass(config=ArbitraryValidationConfig)
class LocationSeoProtocol:
    """
    Step-component output type
    """

    seo: LocationSeoModel


@dataclass(config=ArbitraryValidationConfig)
class LocationFaqsProtocol:
    """
    Step-component output type
    """

    faqs: List[CityFAQModel]


@dataclass(config=ArbitraryValidationConfig)
class LocationSeoExtraProtocol:
    """
    Step-component output type
    """

    seo_extra: List[CitySEOExtraModel]


@dataclass
class AllPopularLocationsProtocol:
    """
    Step-component output type
    """

    cities: List[Dict[str, str]]
    regions: List[Dict[str, str]]
