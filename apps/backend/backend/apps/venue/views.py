"""
backend.apps.venue.views
"""

from backend.apps.venue.resources.creating import Creating
from backend.apps.venue.resources.deleting import Deleting
from backend.apps.venue.resources.listing import Listing
from backend.apps.venue.resources.reading import Reading
from backend.apps.venue.resources.updating import Updating
from backend.utils.views import BaseViewSet


class VenueViewSet(
    BaseViewSet, Creating, Reading, Updating, Deleting, Listing
):
    """
    Views of Caterings
    """

    prefix_api_path = ''
