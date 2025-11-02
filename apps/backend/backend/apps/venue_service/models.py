"""
backend.apps.venue_service.models
"""

from typing import Optional

from pydantic import PositiveInt

from backend.apps.system_service.models import BaseSystemServiceModel


class VenueServiceModel(BaseSystemServiceModel):
    """
    Venue service output model
    """

    venue_service_id: PositiveInt
    venue_id: PositiveInt
    price: float
    price_net: Optional[float] = None
    vat_rate: int
    description: Optional[str]
    is_inventory_enabled: bool
    is_enabled: bool
    is_on_demand: bool
    max_inventory: int
    is_mandatory: bool
    is_venue: bool
    is_space: bool
