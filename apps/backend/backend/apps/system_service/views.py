"""
backend.apps.system_service.views
"""

from backend.apps.system_service.resources.listing import Listing
from backend.utils.views import BaseViewSet


class SystemServiceViewSet(BaseViewSet, Listing):
    """
    Views of Configuration
    """

    prefix_api_path = ''
