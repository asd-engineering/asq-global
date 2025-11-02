"""
backend.apps.coc.views
"""

from backend.apps.coc.resources.reading import Reading
from backend.utils.views import BaseViewSet


class CoCViewSet(BaseViewSet, Reading):
    """
    Views of CoC
    """

    prefix_api_path = 'kvk/'
