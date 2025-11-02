"""
backend.apps.geo.validators.models
"""

from pydantic import BaseModel


class LocationModel(BaseModel):
    """
    Validation model for geo location details.
    """

    longitude: float
    latitude: float
