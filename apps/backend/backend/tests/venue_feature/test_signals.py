"""
backend.tests.venue_feature.test_signals
"""

import pytest

from backend.apps.base.protocols import OutroProtocol, GraphOutroProtocol
from backend.apps.feature.types import FeatureTypes
from backend.apps.venue_feature.models import VenueFeatureModel
from backend.apps.venue_feature.signals.bulk_created import BulkCreated
from backend.apps.venue_feature.signals.bulk_updated import BulkUpdated
from backend.apps.venue_feature.signals.listed_ import Listed_
from backend.apps.venue_feature.signals.listed import Listed
from backend.apps.venue_feature.stores.protocols import VenueFeaturesProtocol
from backend.apps.venue_feature.stores.protocols import (
    BulkDeletedVenueFeaturesProtocol,
)


@pytest.mark.asyncio
class TestSignals:
    _venue_feature_record = {
        'venue_id': 1,
        'feature_id': 1,
        'feature_type': FeatureTypes.VENUE.value,
        'feature_name': 'Name',
    }

    def _get_venue_features_protocol(self):
        return VenueFeaturesProtocol(
            venue_features=[VenueFeatureModel(**self._venue_feature_record)]
        )

    @staticmethod
    def _get_bulk_deleted_venue_features_protocol():
        return BulkDeletedVenueFeaturesProtocol(are_deleted=True)

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (Listed_, '_get_venue_features_protocol', OutroProtocol),
            (Listed, '_get_venue_features_protocol', GraphOutroProtocol),
            (
                BulkCreated,
                '_get_venue_features_protocol',
                OutroProtocol,
            ),
            (
                BulkUpdated,
                '_get_bulk_deleted_venue_features_protocol',
                OutroProtocol,
            ),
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
        assert result.is_ready
