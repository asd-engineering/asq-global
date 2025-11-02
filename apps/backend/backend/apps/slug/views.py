"""
backend.apps.slug.views
"""

from backend.apps.slug.resources.reading import Reading
from backend.utils.views import BaseViewSet


class SlugViewSet(BaseViewSet, Reading):
    """
    Views for Slug
    """

    prefix_api_path = 'page/'
