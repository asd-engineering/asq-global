"""
backend.apps.rel_account_event.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.rel_account_event.stores.protocols import UserEventsProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    UserEventsProtocol -> (
        Listed
    ) -> GraphOutroProtocol
    """

    # Inputs
    _user_events: UserEventsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [event.model_dump() for event in self._user_events.events]

        return GraphOutroProtocol(response=response, is_ready=True)
