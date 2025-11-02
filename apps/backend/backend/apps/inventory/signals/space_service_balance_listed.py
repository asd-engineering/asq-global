"""
backend.apps.inventory.signals.space_service_balance_listed
"""

from backend.reflow import Flowable
from backend.apps.inventory.stores.protocols import SpaceServiceBalanceProtocol
from backend.apps.base.protocols import GraphOutroProtocol


class SpaceServiceBalanceListed(Flowable):
    """
    SpaceServiceBalanceProtocol -> (
        SpaceServiceBalanceListed
    ) -> GraphOutroProtocol
    """

    # Inputs
    _space_service_balance: SpaceServiceBalanceProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        records = self._space_service_balance.space_service_balance_records
        response = [record.model_dump() for record in records]

        return GraphOutroProtocol(response=response, is_ready=True)
