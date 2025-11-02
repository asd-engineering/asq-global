"""
backend.apps.venue_feature.signals.listed_
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.venue_feature.stores.protocols import VenueFeaturesProtocol
from backend.reflow import Flowable


class Listed_(Flowable):
    """
    VenueFeaturesProtocol -> ( Listed_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _all_venue_features: VenueFeaturesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            feature.model_dump()
            for feature in self._all_venue_features.venue_features
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
