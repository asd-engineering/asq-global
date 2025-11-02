"""
backend.apps.cms.views
"""

from backend.apps.cms.resources.cms_webhook import CMSWebhook
from backend.utils.views import BaseViewSet


class CMSViewSet(BaseViewSet, CMSWebhook):
    """
    Views for the CMS
    """

    prefix_api_path = ''
