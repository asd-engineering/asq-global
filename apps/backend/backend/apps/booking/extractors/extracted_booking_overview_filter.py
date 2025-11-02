"""
backend.apps.booking.extractors.extracted_booking_overview_filter
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedBookingOverviewFilterProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedBookingOverviewFilter(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedBookingOverviewFilter
    ) -> ExtractedBookingOverviewFilterProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedBookingOverviewFilterProtocol:
        """
        Producing strongly typed output for other step-components
        """

        date_start = self._graph_intro.request.get('filters', {}).get(
            'date_start'
        )
        date_end = self._graph_intro.request.get('filters', {}).get('date_end')
        try:
            return ExtractedBookingOverviewFilterProtocol(
                date_start=date_start,
                date_end=date_end,
            )
        except ValidationError as e:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
            ) from e
