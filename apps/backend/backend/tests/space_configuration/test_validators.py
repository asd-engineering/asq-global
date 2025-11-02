"""
backend.tests.space_configuration.test_validators
"""

import pytest

from backend.apps.configuration.types import ConfigurationTypes
from backend.apps.configuration_label.models import ConfigurationLabelModel
from backend.apps.configuration_label.stores.protocols import (
    ConfigurationLabelsProtocol,
)
from backend.apps.space_configuration.models import SpaceConfigurationModel
from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
    BulkDeletedSpaceConfigurationsProtocol,
)
from backend.apps.space_configuration.validators.completed_bulk_created_space_configurations import (
    CompletedBulkCreatedSpaceConfigurations,
)
from backend.apps.space_configuration.validators.completed_bulk_updated_space_configurations import (
    CompletedBulkUpdatedSpaceConfigurations,
)


@pytest.mark.asyncio
class TestCompletedBulkCreatedSpaceConfigurations:
    space_configuration_record = {
        'space_id': 1,
        'configuration_id': 1,
        'is_default': True,
        'configuration_price': 10.0,
        'min_guests': 1,
        'max_guests': 50,
        'configuration_type': ConfigurationTypes.U_SHAPE,
    }

    def _get_space_configurations_protocol(self):
        return SpaceConfigurationsProtocol(
            space_configurations=[
                SpaceConfigurationModel(**self.space_configuration_record)
            ]
        )

    async def test_output_success(self):
        completed = CompletedBulkCreatedSpaceConfigurations()

        bulk_created_space_configurations_protocol = (
            self._get_space_configurations_protocol()
        )
        completed.input(bulk_created_space_configurations_protocol)
        await completed.output()

        bulk_created_configuration_labels_protocol = (
            ConfigurationLabelsProtocol(
                configuration_labels=[
                    ConfigurationLabelModel(
                        configuration_id=1,
                        label_id=1,
                    )
                ]
            )
        )
        completed.input(bulk_created_configuration_labels_protocol)

        result = await completed.output()
        assert isinstance(result, SpaceConfigurationsProtocol)
        assert result.space_configurations


@pytest.mark.asyncio
class TestCompletedBulkUpdatedSpaceConfigurations:
    space_configuration_record = {
        'space_id': 1,
        'configuration_id': 1,
        'is_default': True,
        'configuration_price': 10.0,
        'min_guests': 1,
        'max_guests': 50,
        'configuration_type': ConfigurationTypes.U_SHAPE,
    }

    def _get_space_configurations_protocol(self):
        return SpaceConfigurationsProtocol(
            space_configurations=[
                SpaceConfigurationModel(**self.space_configuration_record)
            ]
        )

    async def test_output_success(self):
        completed = CompletedBulkUpdatedSpaceConfigurations()

        bulk_created_space_configurations_protocol = (
            self._get_space_configurations_protocol()
        )
        completed.input(bulk_created_space_configurations_protocol)
        await completed.output()

        bulk_deleted_space_configurations_protocol = (
            BulkDeletedSpaceConfigurationsProtocol(are_deleted=True)
        )
        completed.input(bulk_deleted_space_configurations_protocol)

        result = await completed.output()
        assert isinstance(result, SpaceConfigurationsProtocol)
        assert result.space_configurations
