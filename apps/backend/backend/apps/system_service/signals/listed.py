"""
backend.apps.system_service.signals.listed
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.system_service.stores.protocols import SystemServicesProtocol
from backend.reflow import Flowable


class Listed(Flowable):
    """
    SystemServicesProtocol -> ( Listed ) -> OutroProtocol
    """

    # Inputs
    _system_services: SystemServicesProtocol

    STATUS_CODE = http.HTTPStatus.OK

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        response_data = [
            record.model_dump()
            for record in self._system_services.system_services
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
