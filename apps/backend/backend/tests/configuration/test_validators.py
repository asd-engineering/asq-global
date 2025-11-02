"""
backend.tests.configuration.test_validators
"""

import pytest

from backend.apps.configuration.extractors.protocols import (
    ExtractedConfigurationIdsToDeleteProtocol,
)
from backend.apps.configuration.validators.valid_configuration_ids_to_delete import (
    ValidConfigurationIdsToDelete,
)
from backend.apps.configuration.validators.protocols import (
    ValidConfigurationIdsToDeleteProtocol,
)


@pytest.mark.asyncio
class TestValidConfigurationIdsToDelete:
    @staticmethod
    def _get_extracted_configuration_ids_to_delete_protocol():
        return ExtractedConfigurationIdsToDeleteProtocol(
            configuration_ids_to_delete=[1, 2]
        )

    async def test_valid_configuration_ids_to_delete(self):
        validator = ValidConfigurationIdsToDelete()

        extracted_configuration_ids_to_delete_protocol = (
            self._get_extracted_configuration_ids_to_delete_protocol()
        )
        validator.input(extracted_configuration_ids_to_delete_protocol)

        result = await validator.output()
        assert isinstance(result, ValidConfigurationIdsToDeleteProtocol)
        assert result.configuration_ids_to_delete
