"""
backend.apps.calendar.signals.listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.calendar.stores.protocols import CalendarsProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    CalendarsProtocol -> ( Listed ) -> GraphOutroProtocol
    """

    # Inputs
    _calendars: CalendarsProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            calendar.model_dump() for calendar in self._calendars.calendars
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
