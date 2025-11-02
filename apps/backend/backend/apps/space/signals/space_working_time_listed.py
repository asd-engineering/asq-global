"""
backend.apps.booking.signals.space_working_time_listed
"""

from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.space.stores.protocols import SpaceWorkingTimeProtocol
from backend.reflow import Flowable


class SpaceWorkingTimeListed(Flowable):
    """
    SpaceWorkingTimeProtocol -> ( SpaceWorkingTimeListed ) -> GraphOutroProtocol
    """

    # Inputs
    _space_working_time: SpaceWorkingTimeProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = [
            record.model_dump()
            for record in self._space_working_time.working_time_records
        ]
        return GraphOutroProtocol(response=response, is_ready=True)
