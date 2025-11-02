"""
backend.apps.location.models
"""

from typing import Optional

from pydantic import BaseModel, PositiveInt, ConfigDict

from backend.apps.account.types import LocaleType
from backend.apps.location.types import LocationType


class CitySEOExtraModel(BaseModel):
    """
    The city extra SEO text validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    city_id: PositiveInt
    title: str
    description: str
    language: LocaleType


class CityFAQModel(BaseModel):
    """
    The city FAQs validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    city_id: PositiveInt
    question: str
    answer: str
    language: LocaleType


class LocationSeoModel(BaseModel):
    """
    The location seo validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    location_id: PositiveInt
    h1: str
    h2: Optional[str] = None
    description: Optional[str] = None
    meta_title: str
    meta_description: str
    language: LocaleType


class LocationModel(BaseModel):
    """
    The location validation model
    """

    model_config = ConfigDict(use_enum_values=True)

    seo_entity_id: PositiveInt
    seo_entity_name: str
    seo_entity_type: LocationType
    seo_entity_slug: str
    seo_region_name: Optional[str] = None
    counter: int
    longitude: float
    latitude: float
    video_url: Optional[str] = None
    seo: Optional[LocationSeoModel] = None
