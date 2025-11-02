"""
backend.apps.event.extractors.extracted_event_notification_ids
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.event.extractors.protocols import (
    ExtractedEventNotificationIdsProtocol,
)
from backend.reflow import Flowable


class ExtractedEventNotificationIds(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedEventNotificationIds ) -> ExtractedEventNotificationIdsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedEventNotificationIdsProtocol:
        """
        Producing strongly typed output for other step-components
        """
        request = self._graph_intro.request
        event_notification_ids = request.get('event_notification_ids')
        return ExtractedEventNotificationIdsProtocol(
            event_notification_ids=event_notification_ids
        )
