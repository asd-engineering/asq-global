"""
backend.apps.rel_account_event.extractors.extracted_user_notification_preferences
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.rel_account_event.extractors.protocols import (
    ExtractedUserNotificationPreferencesProtocol,
)
from backend.reflow import Flowable


class ExtractedUserNotificationPreferences(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedUserNotificationPreferences ) -> ExtractedUserNotificationPreferencesProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedUserNotificationPreferencesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        notifications = request.get('input', [])
        return ExtractedUserNotificationPreferencesProtocol(
            notifications=notifications
        )
