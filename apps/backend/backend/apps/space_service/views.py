"""
backend.apps.space_service.views
"""

from backend.apps.space_service.resources.bulk_creating import BulkCreating
from backend.apps.space_service.resources.listing import Listing
from backend.apps.space_service.resources.bulk_updating import BulkUpdating
from backend.utils.views import BaseViewSet


class SpaceServiceViewSet(BaseViewSet, Listing, BulkCreating, BulkUpdating):
    """
    Views for Space Service
    """

    prefix_api_path = ''
