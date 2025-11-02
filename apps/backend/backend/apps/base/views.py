"""
backend.apps.base.views
"""

from backend.apps.base.resources.healthcheck import HealthCheck
from backend.utils.views import BaseViewSet


class GeneralViewSet(BaseViewSet, HealthCheck):
    """
    Views for the base service (such as health check)
    """

    prefix_api_path = ''
