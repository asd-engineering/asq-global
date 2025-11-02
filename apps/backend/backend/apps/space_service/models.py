"""
backend:apps:space_service.models
"""

from typing import Optional

from backend.apps.system_service.models import BaseSystemServiceModel


class _BaseSpaceServiceModel(BaseSystemServiceModel):
    """
    Base space service validation model.
    """

    price: Optional[float] = None
    vat_rate: Optional[int] = None
    is_inventory_enabled: Optional[bool] = False
    is_enabled: Optional[bool] = False
    is_on_demand: Optional[bool] = False
    max_inventory: Optional[int] = None
    is_mandatory: Optional[bool] = False


class SpaceServiceModel(_BaseSpaceServiceModel):
    """
    Space service validation model
    """

    venue_service_id: int
    venue_id: int
    space_id: int
    label_id: int
    is_venue: bool
    is_space: bool
    is_present_in_space: bool


class AvailableSpaceServiceModel(_BaseSpaceServiceModel):
    """
    Space service validation model
    """

    venue_service_id: Optional[int] = None
    venue_id: Optional[int] = None
    is_venue: Optional[bool] = None
    is_space: Optional[bool] = None
    price: Optional[float] = None
    vat_rate: Optional[int] = None
