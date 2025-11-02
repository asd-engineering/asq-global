"""
backend.apps.search.views
"""

from backend.apps.search.resources.searching import Searching
from backend.utils.views import BaseViewSet


class SearchViewSet(BaseViewSet, Searching):
    """
    Views of the `search` application.
    """

    prefix_api_path = ''
