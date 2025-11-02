"""
backend.apps.feature.views
"""

from backend.apps.feature.resources.listing import Listing
from backend.utils.views import BaseViewSet


class FeatureViewSet(BaseViewSet, Listing):
    """
    Views of Feature
    """

    prefix_api_path = ''
