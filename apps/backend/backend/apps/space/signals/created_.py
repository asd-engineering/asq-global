"""
backend.apps.space.signals.created
"""

import http

from aiohttp import web

from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.space_category.stores.protocols import (
    SpaceCategoriesProtocol,
)
from backend.apps.space_service.stores.protocols import SpaceServicesProtocol
from backend.reflow import Flowable


class Created_(Flowable):
    """
    SpaceProtocol |
    SpaceCategoriesProtocol |
    SpaceServicesProtocol |
    AnalyticsWebhookProtocol -> ( Created ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.CREATED

    # Inputs
    _analytics_webhook: AnalyticsWebhookProtocol
    _space: SpaceProtocol
    _space_categories: SpaceCategoriesProtocol
    _space_services: SpaceServicesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = (
            self._space.space.model_dump() if self._space.space else {}
        )
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
