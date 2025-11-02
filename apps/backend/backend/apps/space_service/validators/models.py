"""
backend.apps.space_service.validators.models
"""

from typing import Optional

from backend.apps.venue_service.validators.models import (
    VenueServiceInputModel,
    VenueServiceUpdateInputModel,
)


class SpaceServicesCreateModel(VenueServiceInputModel):
    """
    Validation model for Space Service creation
    """

    is_present_in_space: bool = True


class SpaceServicesUpdateModel(VenueServiceUpdateInputModel):
    """
    Validation model for Space Service creation
    """

    is_present_in_space: Optional[bool] = False
