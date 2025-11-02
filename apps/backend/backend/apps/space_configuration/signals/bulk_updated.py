"""
backend.apps.space_configuration.signals.bulk_updated
"""
import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
)
from backend.reflow import Flowable


class BulkUpdated(Flowable):
    """
    SpaceConfigurationsProtocol -> (
        BulkUpdated
    ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _space_configurations: SpaceConfigurationsProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            record.model_dump()
            for record in self._space_configurations.space_configurations
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
