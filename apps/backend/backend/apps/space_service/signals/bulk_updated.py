"""
backend.apps.space_service.signals.bulk_updated
"""

import http

from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.space_service.validators.protocols import (
    CompletedBulkUpdatedSpaceServicesProtocol,
)
from backend.reflow import Flowable


class BulkUpdated(Flowable):
    """
    CompletedBulkUpdatedSpaceServicesProtocol -> ( BulkUpdated )
        -> OutroProtocol
    """

    # Inputs
    _completed_bulk_updated_services: CompletedBulkUpdatedSpaceServicesProtocol

    def is_active(self) -> bool:
        """
        Checks if step-component is ready for output
        """

        return super().is_active() and (
            self._completed_bulk_updated_services
            or self._completed_bulk_updated_services.are_deleted
        )

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        response_data = []

        if self._completed_bulk_updated_services.space_service_records:
            response_data = [
                record.model_dump()
                for record in self._completed_bulk_updated_services.space_service_records
            ]

        response = web.json_response(response_data, status=http.HTTPStatus.OK)

        return OutroProtocol(response=response, is_ready=True)
