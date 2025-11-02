"""
backend.apps.event.extractors.extracted_event_notification_id
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.event.extractors.protocols import (
    ExtractedEventNotificationIdProtocol,
)
from backend.reflow import Flowable


class ExtractedEventNotificationId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedEventNotificationId ) -> ExtractedEventNotificationIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedEventNotificationIdProtocol:
        """
        Producing strongly typed output for other step-components
        """
        request = self._graph_intro.request
        event_notification_id = request.get('event_notification_id')
        return ExtractedEventNotificationIdProtocol(
            event_notification_id=event_notification_id
        )
