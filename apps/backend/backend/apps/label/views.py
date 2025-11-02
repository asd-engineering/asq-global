"""
backend.apps.label.views
"""

from backend.apps.label.resources.listing import Listing
from backend.utils.views import BaseViewSet


class LabelViewSet(BaseViewSet, Listing):
    """
    Views of Label
    """

    prefix_api_path = ''
