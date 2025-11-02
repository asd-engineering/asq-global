"""
backend.apps.venue_feature.signals.bulk_created
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.venue_feature.stores.protocols import VenueFeaturesProtocol
from backend.reflow import Flowable


class BulkCreated(Flowable):
    """
    VenueFeaturesProtocol -> ( BulkCreated ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.CREATED

    # Inputs
    _bulk_created_venue_features: VenueFeaturesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            feature.model_dump()
            for feature in self._bulk_created_venue_features.venue_features
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
