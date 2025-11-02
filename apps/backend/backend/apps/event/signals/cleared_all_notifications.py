"""
backend.apps.event.signals.cleared_all_notifications
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.event.stores.protocols import EventNotificationsProtocol
from backend.reflow import Flowable


class ClearedAllNotifications(Flowable):
    """
    EventNotificationsProtocol -> (
        ClearedAllNotifications
    ) -> GraphOutroProtocol
    """

    # Inputs
    _event_notifications: EventNotificationsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        response = [
            event.model_dump()
            for event in self._event_notifications.event_notifications
        ]

        return GraphOutroProtocol(response=response, is_ready=True)
