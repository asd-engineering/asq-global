"""
backend.tests.configuration_label.test_stores
"""

import pytest

from backend.apps.configuration.types import ConfigurationTypes
from backend.apps.configuration_label.stores.bulk_created_configuration_labels import (
    BulkCreatedConfigurationLabels,
)
from backend.apps.configuration_label.stores.protocols import (
    ConfigurationLabelsProtocol,
)
from backend.apps.label.extractors.protocols import ExtractedLabelIdProtocol
from backend.apps.space_configuration.models import SpaceConfigurationModel
from backend.apps.space_configuration.stores.protocols import (
    SpaceConfigurationsProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.exceptions import NotFoundError


@pytest.mark.asyncio
class TestBulkCreatedConfigurationLabels:
    @staticmethod
    def _get_extracted_label_id_protocol(is_fake=False):
        label_id = 999999 if is_fake else 1
        return ExtractedLabelIdProtocol(label_id=label_id)

    @staticmethod
    def _get_valid_bulk_created_space_configurations_protocol():
        record = {
            'space_id': 1,
            'configuration_id': 1,
            'is_default': False,
            'configuration_price': 20.0,
            'min_guests': 10,
            'max_guests': 50,
            'configuration_type': ConfigurationTypes.BLOCK.value,
        }
        return SpaceConfigurationsProtocol(
            space_configurations=[
                SpaceConfigurationModel.model_validate(record)
            ]
        )

    @pytest.mark.parametrize(
        'is_fake_label,expected_error',
        [
            (False, not_raises(NotFoundError)),
            (True, pytest.raises(NotFoundError)),
        ],
    )
    async def test_bulk_created_configuration_labels(
        self, db_protocol_rollback, is_fake_label, expected_error
    ):
        bulk_created_configuration_labels = BulkCreatedConfigurationLabels()

        bulk_created_configuration_labels.input(db_protocol_rollback)
        assert not bulk_created_configuration_labels.is_active()

        extracted_label_id_protocol = self._get_extracted_label_id_protocol(
            is_fake_label
        )
        bulk_created_configuration_labels.input(extracted_label_id_protocol)
        assert not bulk_created_configuration_labels.is_active()

        valid_bulk_created_space_configurations_protocol = (
            self._get_valid_bulk_created_space_configurations_protocol()
        )
        bulk_created_configuration_labels.input(
            valid_bulk_created_space_configurations_protocol
        )
        assert bulk_created_configuration_labels.is_active()

        with expected_error:
            result = await bulk_created_configuration_labels.output()
            assert isinstance(result, ConfigurationLabelsProtocol)
            assert result.configuration_labels
