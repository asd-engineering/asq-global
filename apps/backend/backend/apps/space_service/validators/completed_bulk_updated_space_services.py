"""
backend.apps.space_service.validators.completed_bulk_updated_space_services
"""

from backend.apps.space_service.stores.protocols import (
    BulkDeletedSpaceServicesProtocol,
)
from backend.apps.space_service.stores.protocols import SpaceServicesProtocol
from backend.apps.space_service.validators.protocols import (
    CompletedBulkUpdatedSpaceServicesProtocol,
)
from backend.reflow import Flowable


class CompletedBulkUpdatedSpaceServices(Flowable):
    """
    SpaceServicesProtocol |
    BulkDeletedSpaceServicesProtocol -> (
        CompletedBulkUpdatedSpaceServices
    ) -> CompletedBulkUpdatedSpaceServicesProtocol
    """

    # Inputs
    _bulk_updated_space_services: SpaceServicesProtocol
    _bulk_deleted_space_services: BulkDeletedSpaceServicesProtocol

    async def output(self) -> CompletedBulkUpdatedSpaceServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        services = self._bulk_updated_space_services.space_services

        if services or self._bulk_deleted_space_services.are_deleted:
            return CompletedBulkUpdatedSpaceServicesProtocol(
                space_service_records=services,
                are_deleted=self._bulk_deleted_space_services.are_deleted,
                are_updated=bool(services),
            )

        # Otherwise
        return CompletedBulkUpdatedSpaceServicesProtocol(
            space_service_records=[], are_deleted=False, are_updated=False
        )
