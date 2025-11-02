"""
backend.apps.calendar.signals.calendar_data_listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.calendar.stores.protocols import SpacesCalendarDataProtocol
from backend.reflow import Flowable


class CalendarDataListed(Flowable):
    """
    SpacesCalendarDataProtocol -> ( CalendarDataListed ) -> GraphOutroProtocol
    """

    # Inputs
    _spaces_calendar_data: SpacesCalendarDataProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            data.model_dump()
            for data in self._spaces_calendar_data.calendar_data
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
