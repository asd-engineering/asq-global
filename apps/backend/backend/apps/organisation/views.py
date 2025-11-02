"""
backend.apps.organisation.views
"""

from backend.utils.views import BaseViewSet
from backend.apps.organisation.resources.creating import Creating
from backend.apps.organisation.resources.reading import Reading
from backend.apps.organisation.resources.updating import Updating


class OrganisationViewSet(BaseViewSet, Creating, Reading, Updating):
    """
    Views of Organisations
    """

    prefix_api_path = ''
