"""
backend.apps.booking.signals.calculated
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.booking.stores.protocols import BookingCalculationProtocol
from backend.reflow import Flowable


class Calculated(Flowable):
    """
    BookingCalculationProtocol -> ( Calculated ) -> GraphOutroProtocol
    """

    # Inputs
    _booking_calculation: BookingCalculationProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._booking_calculation.booking_calculation.model_dump()
        return GraphOutroProtocol(response=response, is_ready=True)
