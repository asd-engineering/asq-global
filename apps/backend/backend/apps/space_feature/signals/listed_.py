"""
backend.apps.space_feature.signals.listed_
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.space_feature.stores.protocols import SpaceFeaturesProtocol
from backend.reflow import Flowable


class Listed_(Flowable):
    """
    Preparing data for response
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _all_space_features: SpaceFeaturesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            record.model_dump()
            for record in self._all_space_features.space_features
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
