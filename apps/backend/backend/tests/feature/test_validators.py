"""
backend.tests.feature.test_validators
"""

import pytest

from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsProtocol,
)
from backend.apps.feature.extractors.protocols import (
    ExtractedFeatureIdsToDeleteProtocol,
)
from backend.apps.feature.validators.valid_feature_ids import ValidFeatureIds
from backend.apps.feature.validators.valid_feature_ids_to_delete import (
    ValidFeatureIdsToDelete,
)
from backend.apps.feature.validators.protocols import ValidFeatureIdsProtocol
from backend.apps.feature.validators.protocols import (
    ValidFeatureIdsToDeleteProtocol,
)


@pytest.mark.asyncio
class TestValidFeatureIds:
    @staticmethod
    def _get_extracted_feature_ids_protocol():
        return ExtractedFeatureIdsProtocol(feature_ids=[1, 2, 3])

    async def test_valid_feature_ids(self):
        validator = ValidFeatureIds()

        extracted_feature_ids_protocol = (
            self._get_extracted_feature_ids_protocol()
        )
        validator.input(extracted_feature_ids_protocol)

        result = await validator.output()

        assert isinstance(result, ValidFeatureIdsProtocol)
        assert result.feature_ids


@pytest.mark.asyncio
class TestValidFeatureIdsToDelete:
    @staticmethod
    def _get_extracted_feature_ids_to_delete_protocol():
        return ExtractedFeatureIdsToDeleteProtocol(
            feature_ids_to_delete=[1, 2]
        )

    async def test_valid_feature_ids_to_delete(self):
        validator = ValidFeatureIdsToDelete()

        extracted_feature_ids_to_delete_protocol = (
            self._get_extracted_feature_ids_to_delete_protocol()
        )
        validator.input(extracted_feature_ids_to_delete_protocol)

        result = await validator.output()
        assert isinstance(result, ValidFeatureIdsToDeleteProtocol)
        assert result.feature_ids_to_delete
