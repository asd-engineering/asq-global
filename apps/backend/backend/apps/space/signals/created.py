"""
backend.apps.space.signals.created
"""
from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import GraphOutroProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.reflow import Flowable


class Created(Flowable):
    """
    SpaceProtocol |
    AnalyticsWebhookProtocol -> ( Created ) -> GraphOutroProtocol
    """

    # Inputs
    _analytics_webhook: AnalyticsWebhookProtocol
    _space: SpaceProtocol

    async def output(self) -> GraphOutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = self._space.space.model_dump() if self._space.space else {}
        return GraphOutroProtocol(response=response, is_ready=True)
