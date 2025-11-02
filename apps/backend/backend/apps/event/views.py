"""
backend.apps.event.views
"""

from backend.apps.event.resources.email_delivery_webhook import (
    EmailDeliveryWebhook,
)
from backend.utils.views import BaseViewSet


class EventViewSet(BaseViewSet, EmailDeliveryWebhook):
    """
    Views for the Event
    """

    prefix_api_path = ''
