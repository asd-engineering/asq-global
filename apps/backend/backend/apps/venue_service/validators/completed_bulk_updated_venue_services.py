"""
backend.apps.venue_service.validators.completed_bulk_updated_venue_services
"""

from backend.apps.venue_service.stores.protocols import (
    BulkDeletedVenueServicesProtocol,
)
from backend.apps.venue_service.stores.protocols import VenueServicesProtocol
from backend.apps.venue_service.validators.protocols import (
    CompletedBulkUpdatedVenueServicesProtocol,
)
from backend.reflow import Flowable


class CompletedBulkUpdatedVenueServices(Flowable):
    """
    VenueServicesProtocol |
    BulkDeletedVenueServicesProtocol -> (
        CompletedBulkUpdatedVenueServices
    ) -> CompletedBulkUpdatedVenueServicesProtocol
    """

    # Inputs
    _bulk_updated_venue_services: VenueServicesProtocol
    _bulk_deleted_venue_services: BulkDeletedVenueServicesProtocol

    async def output(self) -> CompletedBulkUpdatedVenueServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if (
            self._bulk_updated_venue_services
            or self._bulk_deleted_venue_services.are_deleted
        ):
            return CompletedBulkUpdatedVenueServicesProtocol(
                venue_service_records=self._bulk_updated_venue_services.venue_services,
                are_deleted=self._bulk_deleted_venue_services.are_deleted,
                are_updated=bool(
                    self._bulk_updated_venue_services.venue_services
                ),
            )

        # Otherwise
        return CompletedBulkUpdatedVenueServicesProtocol(
            venue_service_records=[], are_deleted=False, are_updated=False
        )
