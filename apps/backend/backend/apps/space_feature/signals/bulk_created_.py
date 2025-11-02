"""
backend.apps.space_feature.signals.bulk_created_
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.space_feature.stores.protocols import (
    SpaceFeaturesProtocol,
)
from backend.reflow import Flowable


class BulkCreated_(Flowable):
    """
    SpaceFeaturesProtocol -> ( BulkCreated_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.CREATED

    # Inputs
    _bulk_created_space_features: SpaceFeaturesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            record.model_dump()
            for record in self._bulk_created_space_features.space_features
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
