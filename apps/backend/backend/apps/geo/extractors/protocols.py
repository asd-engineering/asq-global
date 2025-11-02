"""
backend.apps.geo.extractors.protocols
"""

from typing import Optional

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.account.types import LocaleType
from backend.apps.base.validators.annotated_validators import SanitizedStr
from backend.apps.geo.validators.models import LocationModel


@dataclass
class ExtractedGeoIdProtocol:
    """
    Step-component output type
    """

    geo_id: PositiveInt


@dataclass
class ExtractedPlacesIdsProtocol:
    """
    Step-component output type
    """

    place_id: Optional[str]
    finance_place_id: Optional[str]


@dataclass
class ExtractedPlacesAutocompleteProtocol:
    """
    Step-component output type
    """

    autocomplete_request: SanitizedStr
    language: LocaleType


@dataclass
class ExtractedPlacesAddressProtocol:
    """
    Step-component output type
    """

    address: SanitizedStr


@dataclass
class ExtractedLocationProtocol:
    """
    Step-component output type
    """

    location: Optional[LocationModel]


@dataclass
class ExtractedGoogleSessionTokenProtocol:
    """
    Step-component output type
    """

    google_session_token: Optional[str]
