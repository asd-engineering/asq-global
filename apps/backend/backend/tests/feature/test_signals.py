"""
backend.tests.feature.test_signals
"""

import pytest
from backend.apps.base.protocols import (
    OutroProtocol,
)
from backend.apps.feature.models import FeatureModel
from backend.apps.feature.types import FeatureTypes
from backend.apps.feature.signals.listed import Listed
from backend.apps.feature.stores.protocols import FeaturesProtocol


@pytest.mark.asyncio
class TestListed:
    @staticmethod
    def _get_all_features_protocol():
        record = {
            'feature_id': 1,
            'feature_type': FeatureTypes.SPACE.value,
            'feature_name': 'Name',
        }
        return FeaturesProtocol(features=[FeatureModel.model_validate(record)])

    async def test_listed(self):
        listed = Listed()

        all_features_protocol = self._get_all_features_protocol()
        listed.input(all_features_protocol)

        result = await listed.output()
        assert isinstance(result, OutroProtocol)
        assert result.response.status == 200
