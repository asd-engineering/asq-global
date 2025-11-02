"""
backend.apps.calendar.views
"""

from backend.apps.calendar.resources.notification_webhook import (
    NotificationWebhook,
)
from backend.utils.views import BaseViewSet


class CalendarViewSet(BaseViewSet, NotificationWebhook):
    """
    Views for the Calendar
    """

    prefix_api_path = ''
