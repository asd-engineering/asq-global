"""
backend.apps.space.views
"""

from backend.apps.space.resources.creating import Creating
from backend.apps.space.resources.deleting import Deleting
from backend.apps.space.resources.listing import Listing
from backend.apps.space.resources.reading import Reading
from backend.apps.space.resources.updating import Updating
from backend.utils.views import BaseViewSet


class SpaceViewSet(
    BaseViewSet, Listing, Reading, Deleting, Creating, Updating
):
    """
    Views for Space
    """

    prefix_api_path = ''
