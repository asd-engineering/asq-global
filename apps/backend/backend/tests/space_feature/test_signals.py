"""
backend.tests.space_feature.test_signals
"""

import pytest

from backend.apps.base.protocols import OutroProtocol, GraphOutroProtocol
from backend.apps.feature.types import FeatureTypes
from backend.apps.space_feature.models import SpaceFeatureModel
from backend.apps.space_feature.stores.protocols import SpaceFeaturesProtocol
from backend.apps.space_feature.signals.bulk_created_ import BulkCreated_
from backend.apps.space_feature.signals.bulk_created import BulkCreated
from backend.apps.space_feature.signals.listed_ import Listed_
from backend.apps.space_feature.signals.listed import Listed


@pytest.mark.asyncio
class TestSignals:
    _space_feature_record = {
        'space_id': 1,
        'feature_id': 1,
        'feature_type': FeatureTypes.SPACE.value,
        'feature_name': 'Feature name',
    }

    def _get_space_features_protocol(self):
        return SpaceFeaturesProtocol(
            space_features=[SpaceFeatureModel(**self._space_feature_record)]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                BulkCreated_,
                '_get_space_features_protocol',
                OutroProtocol,
            ),
            (
                BulkCreated,
                '_get_space_features_protocol',
                GraphOutroProtocol,
            ),
            (Listed_, '_get_space_features_protocol', OutroProtocol),
            (Listed, '_get_space_features_protocol', GraphOutroProtocol),
        ],
    )
    async def test_signals(
        self, signal_class, protocol_func, expected_output_protocol
    ):
        signal_ = signal_class()

        input_protocol = getattr(self, protocol_func)()
        signal_.input(input_protocol)
        assert signal_.is_active()

        result = await signal_.output()

        assert isinstance(result, expected_output_protocol)
        assert hasattr(result, 'response')
        assert hasattr(result, 'is_ready')
        assert result.is_ready
