"""
backend.apps.geo.views
"""

from backend.apps.geo.resources.reading import Reading
from backend.utils.views import BaseViewSet


class GeoViewSet(BaseViewSet, Reading):
    """
    Views for Geo
    """

    prefix_api_path = 'geo/'
