"""
backend.apps.event.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.event.stores.protocols import (
    EventNotificationsProtocol,
    EventsProtocol,
)
from backend.reflow import Flowable


class Listed(Flowable):
    """
    EventNotificationsProtocol -> (
        Listed
    ) -> GraphOutroProtocol
    """

    # Inputs
    _event_notifications: EventNotificationsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            notification.model_dump()
            for notification in self._event_notifications.event_notifications
        ]

        return GraphOutroProtocol(response=response, is_ready=True)


class ListedSystemEvents(Flowable):
    """
    EventsProtocol -> (
        ListedSystemEvents
    ) -> GraphOutroProtocol
    """

    # Inputs
    _events: EventsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [event.model_dump() for event in self._events.events]

        return GraphOutroProtocol(response=response, is_ready=True)
