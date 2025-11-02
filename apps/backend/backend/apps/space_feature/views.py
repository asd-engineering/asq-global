"""
backend.apps.space_feature.views
"""

from backend.apps.space_feature.resources.listing import Listing
from backend.apps.space_feature.resources.bulk_creating import BulkCreating
from backend.utils.views import BaseViewSet


class SpaceFeatureViewSet(BaseViewSet, Listing, BulkCreating):
    """
    Views of Space Feature
    """

    prefix_api_path = ''
