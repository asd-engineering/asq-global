"""
backend.apps.space_configuration.validators.completed_bulk_created_space_configurations
"""

from backend.apps.configuration_label.stores.protocols import (
    ConfigurationLabelsProtocol,
)
from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
)
from backend.reflow import Flowable


class CompletedBulkCreatedSpaceConfigurations(Flowable):
    """
    SpaceConfigurationsProtocol |
    ConfigurationLabelsProtocol -> (
        CompletedBulkCreateSpaceConfigurations
    ) -> SpaceConfigurationsProtocol
    """

    # Inputs
    _bulk_created_space_configurations: SpaceConfigurationsProtocol
    _bulk_created_configuration_labels: ConfigurationLabelsProtocol

    async def output(self) -> SpaceConfigurationsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        return SpaceConfigurationsProtocol(
            space_configurations=self._bulk_created_space_configurations.space_configurations
        )
