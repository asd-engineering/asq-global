"""
backend.apps.booking.extractors.extracted_calculation_details
"""

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking.extractors.protocols import (
    ExtractedCalculationDetailsProtocol,
)
from backend.reflow import Flowable


class ExtractedCalculationDetails(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedCalculationDetails
    ) -> ExtractedCalculationDetailsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCalculationDetailsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        calculation_details = self._graph_intro.request.get('input', {})
        return ExtractedCalculationDetailsProtocol(
            preliminary_calculation_details=calculation_details
        )
