"""
backend.apps.venue.signals.deleted
"""

import http

from aiohttp import web

from backend.apps.analytics.stores.protocols import AnalyticsWebhookProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.apps.venue.stores.protocols import (
    VenueProtocol,
)
from backend.reflow import Flowable


class Deleted(Flowable):
    """
    VenueProtocol |
    AnalyticsWebhookProtocol -> ( Deleted ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.NO_CONTENT

    # Inputs
    _analytics_webhook: AnalyticsWebhookProtocol
    _venue: VenueProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response = web.json_response(status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
