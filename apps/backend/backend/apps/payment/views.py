"""
backend.apps.payment.views
"""

from backend.apps.payment.resources.status_altering import StatusAltering
from backend.utils.views import BaseViewSet


class PaymentViewSet(BaseViewSet, StatusAltering):
    """
    Views for the Payment
    """

    prefix_api_path = ''
