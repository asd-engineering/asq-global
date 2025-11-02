"""
backend.apps.image.views
"""

from backend.apps.image.resources.account_avatar_deleting import AvatarDeleting
from backend.apps.image.resources.creating import Creating
from backend.apps.image.resources.listing import Listing
from backend.apps.image.resources.collection_image_deleting import (
    CollectionLogoDeleting,
)
from backend.apps.image.resources.reading import Reading
from backend.apps.image.resources.updating import Updating
from backend.utils.views import BaseViewSet


class ImageViewSet(
    BaseViewSet,
    Creating,
    Listing,
    Reading,
    Updating,
    AvatarDeleting,
    CollectionLogoDeleting,
):
    """
    Views for Image
    """

    prefix_api_path = ''
