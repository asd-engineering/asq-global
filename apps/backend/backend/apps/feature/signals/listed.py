"""
backend.apps.feature.signals.listed
"""

import http

from aiohttp import web

from backend.apps.feature.stores.protocols import FeaturesProtocol
from backend.apps.base.protocols import OutroProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    FeaturesProtocol -> ( Listed ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _features: FeaturesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        response_data = [
            record.model_dump() for record in self._features.features
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
