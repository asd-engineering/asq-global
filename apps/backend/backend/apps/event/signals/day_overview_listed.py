"""
backend.apps.event.signals.day_overview_listed
"""

from backend.apps.event.stores.protocols import DayOverviewProtocol
from backend.reflow import Flowable
from backend.apps.base.protocols import GraphOutroProtocol


class DayOverviewListed(Flowable):
    """
    DayOverviewProtocol -> (
        DayOverviewListed
    ) -> GraphOutroProtocol
    """

    # Inputs
    _bookings: DayOverviewProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        response = [
            booking.model_dump() for booking in self._bookings.bookings
        ]

        return GraphOutroProtocol(response=response, is_ready=True)
