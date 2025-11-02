"""
backend.apps.space_configuration.validators
.completed_bulk_updated_space_configurations
"""

from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
    BulkDeletedSpaceConfigurationsProtocol,
)
from backend.reflow import Flowable


class CompletedBulkUpdatedSpaceConfigurations(Flowable):
    """
    SpaceConfigurationsProtocol |
    BulkDeletedSpaceConfigurationsProtocol -> (
        CompletedBulkUpdatedSpaceConfigurations
    ) -> SpaceConfigurationsProtocol
    """

    # Inputs
    _bulk_updated_space_configurations: SpaceConfigurationsProtocol
    _bulk_deleted_space_configurations: BulkDeletedSpaceConfigurationsProtocol

    async def output(self) -> SpaceConfigurationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        return SpaceConfigurationsProtocol(
            space_configurations=self._bulk_updated_space_configurations.space_configurations
        )
