"""
backend.apps.admin.views
"""

from backend.apps.admin.resources.account_retrieving import AccountRetrieving
from backend.utils.views import BaseViewSet


class AdminViewSet(
    BaseViewSet,
    AccountRetrieving,
):
    """
    Views of Admin
    """

    prefix_api_path = 'admin/'
