"""
backend.apps.calendar.extractors.extracted_calendar_data
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.calendar.extractors.protocols import (
    ExtractedCalendarDataProtocol,
)
from backend.reflow import Flowable


class ExtractedCalendarData(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedCalendarData ) -> ExtractedCalendarDataProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCalendarDataProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        week = request.get('week')
        months = request.get('months')
        year = request.get('year')

        return ExtractedCalendarDataProtocol(
            week=week, months=months, year=year
        )
