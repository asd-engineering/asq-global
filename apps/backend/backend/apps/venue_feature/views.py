"""
backend.apps.venue_feature.views
"""

from backend.apps.venue_feature.resources.bulk_creating import BulkCreating
from backend.apps.venue_feature.resources.bulk_updating import BulkUpdating
from backend.apps.venue_feature.resources.listing import Listing
from backend.utils.views import BaseViewSet


class VenueFeatureViewSet(BaseViewSet, BulkCreating, BulkUpdating, Listing):
    """
    Views of Venue Feature
    """

    prefix_api_path = ''
