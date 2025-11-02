"""
backend.apps.configuration.views
"""

from backend.apps.configuration.resources import Listing
from backend.utils.views import BaseViewSet


class ConfigurationViewSet(BaseViewSet, Listing):
    """
    Views of Configuration
    """

    prefix_api_path = ''
