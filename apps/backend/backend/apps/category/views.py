"""
backend.apps.category.views
"""

from backend.apps.category.resources.listing import Listing
from backend.utils.views import BaseViewSet


class CategoryViewSet(BaseViewSet, Listing):
    """
    Views of Category
    """

    prefix_api_path = ''
