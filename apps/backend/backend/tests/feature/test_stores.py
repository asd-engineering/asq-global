"""
backend.tests.feature.test_stores
"""

import pytest
from backend.apps.feature.stores.all_features import AllGlobalFeatures
from backend.apps.feature.stores.all_features import AllSpaceFeatures
from backend.apps.feature.stores.all_features import AllVenueFeatures
from backend.apps.feature.stores.protocols import FeaturesProtocol


@pytest.mark.asyncio
class TestAllFeatures:
    @pytest.mark.parametrize(
        'store_class', [AllSpaceFeatures, AllVenueFeatures, AllGlobalFeatures]
    )
    async def test_all_features(self, db_protocol_rollback, store_class):
        all_features = store_class()

        all_features.input(db_protocol_rollback)
        assert all_features.is_active()

        result = await all_features.output()
        assert isinstance(result, FeaturesProtocol)
        assert result.features

        # https://asq.atlassian.net/browse/WM-2269
        if store_class == AllVenueFeatures:
            assert 'restaurant' in (
                feature.feature_name for feature in result.features
            )
