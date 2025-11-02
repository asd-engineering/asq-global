"""
backend.apps.event.signals.deleted_notification
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.event.stores.protocols import EventNotificationProtocol
from backend.reflow import Flowable


class DeletedNotificationSignal(Flowable):
    """
    EventNotificationProtocol -> (
        DeletedNotificationSignal
    ) -> GraphOutroProtocol
    """

    # Inputs
    _event_notification: EventNotificationProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._event_notification.event_notification.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
