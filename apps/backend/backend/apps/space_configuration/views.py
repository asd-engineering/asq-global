"""
backend.apps.space_configuration.views
"""

from backend.apps.space_configuration.resources.bulk_creating import (
    BulkCreating,
)
from backend.apps.space_configuration.resources.bulk_updating import (
    BulkUpdating,
)
from backend.apps.space_configuration.resources.listing import Listing
from backend.utils.views import BaseViewSet


class SpaceConfigurationViewSet(
    BaseViewSet, BulkCreating, Listing, BulkUpdating
):
    """
    Views for Space
    """

    prefix_api_path = ''
