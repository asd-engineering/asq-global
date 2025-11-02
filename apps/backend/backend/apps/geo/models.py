"""
backend.apps.geo.models
"""

from typing import Optional, Any, Dict

from pydantic import BaseModel, PositiveInt


class GeoPlaceJsonModel(BaseModel):
    """
    Geo place JSON validation model
    """

    geo_id: PositiveInt
    geo_place_json: Dict[str, Any]
    is_partial: Optional[bool] = None


class GeoModel(BaseModel):
    """
    Geo validation model
    """

    geo_id: PositiveInt
    place_id: str
    longitude: float
    latitude: float
    city: str
    street: str
    street_number: str
    region: Optional[str] = None
    address: str
    postal_code: str
    country_code: str
    seo_entity_slug: Optional[str] = None
