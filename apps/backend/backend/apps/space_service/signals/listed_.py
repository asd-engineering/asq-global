"""
backend.apps.space_service.signals.listed_
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.space_service.stores.protocols import (
    SpaceServicesProtocol,
    AvailableSpaceServicesProtocol,
)
from backend.reflow import Flowable


class ListedAllSpaceServices_(Flowable):
    """
    SpaceServicesProtocol -> ( ListedAllSpaceServices_ ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _all_space_services: SpaceServicesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            record.model_dump()
            for record in self._all_space_services.space_services
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)


class ListedAvailableSpaceServices(Flowable):
    """
    AvailableSpaceServicesProtocol -> ( Listed ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _all_available_space_services: AvailableSpaceServicesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        response_data = [
            record.model_dump()
            for record in self._all_available_space_services.space_services
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)

        return OutroProtocol(response=response, is_ready=True)
