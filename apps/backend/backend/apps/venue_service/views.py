"""
backend.apps.venue_service.views
"""

from backend.apps.venue_service.resources.bulk_creating import BulkCreating
from backend.apps.venue_service.resources.bulk_updating import BulkUpdating
from backend.apps.venue_service.resources.listing import Listing
from backend.utils.views import BaseViewSet


class VenueServiceViewSet(BaseViewSet, Listing, BulkCreating, BulkUpdating):
    """
    Views for Venue Service
    """

    prefix_api_path = ''
