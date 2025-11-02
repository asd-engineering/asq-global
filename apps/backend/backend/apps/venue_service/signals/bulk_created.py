"""
backend.apps.venue_service.signals.bulk_created
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.space_service.stores.protocols import SpaceServicesProtocol
from backend.apps.venue_service.stores.protocols import VenueServicesProtocol
from backend.reflow import Flowable


class BulkCreated(Flowable):
    """
    VenueServicesProtocol |
    SpaceServicesProtocol -> ( BulkCreated ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.CREATED

    # Inputs
    _bulk_created_space_services: SpaceServicesProtocol
    _bulk_created_venue_services: VenueServicesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = [
            record.model_dump()
            for record in self._bulk_created_venue_services.venue_services
        ]
        response = web.json_response(response_data, status=self.STATUS_CODE)
        return OutroProtocol(response=response, is_ready=True)
