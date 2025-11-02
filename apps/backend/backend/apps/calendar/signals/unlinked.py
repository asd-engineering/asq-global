"""
backend.apps.calendar.signals.unlinked
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.calendar.stores.protocols import CalendarProtocol
from backend.apps.space.stores.protocols import SpacesAvailabilityProtocol
from backend.reflow import Flowable


class Unlinked(Flowable):
    """
    CalendarProtocol |
    SpacesAvailabilityProtocol -> ( Unlinked ) -> GraphOutroProtocol
    """

    # Inputs
    _spaces_availability: SpacesAvailabilityProtocol
    _unlinked_calendar: CalendarProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._unlinked_calendar.calendar.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
