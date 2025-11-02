"""
backend.apps.venue_service.signals.bulk_updated
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.venue_service.validators.protocols import (
    CompletedBulkUpdatedVenueServicesProtocol,
)
from backend.reflow import Flowable


class BulkUpdated(Flowable):
    """
    CompletedBulkUpdatedVenueServicesProtocol -> ( BulkUpdated )
        -> OutroProtocol
    """

    STATUS_CODE: int

    # Inputs
    _completed_bulk_updated_venue_services: CompletedBulkUpdatedVenueServicesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """
        response_data = []

        if (
            self._completed_bulk_updated_venue_services.are_deleted
            and not self._completed_bulk_updated_venue_services.are_updated
        ):
            self.STATUS_CODE = http.HTTPStatus.NO_CONTENT
        else:
            self.STATUS_CODE = http.HTTPStatus.OK

        if self._completed_bulk_updated_venue_services.venue_service_records:
            response_data = [
                record.model_dump()
                for record in self._completed_bulk_updated_venue_services.venue_service_records
            ]

        if self.STATUS_CODE == http.HTTPStatus.NO_CONTENT:
            response = web.json_response(status=self.STATUS_CODE)
        else:
            response = web.json_response(
                response_data, status=self.STATUS_CODE
            )

        return OutroProtocol(response=response, is_ready=True)
