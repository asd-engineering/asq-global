"""
backend.tests.feature.test_resources
"""

import http

import pytest

from backend.apps.feature.types import FeatureTypes


class TestListing:
    """
    Test cases for Listing
    """

    @pytest.mark.parametrize(
        'feature_type',
        [
            'global',
            'space',
            'venue',
        ],
    )
    @pytest.mark.asyncio
    async def test_list_features(
        self,
        web_app,  # conftest fixture
        aiohttp_client,  # pytest fixture
        feature_type,
    ):
        """
        Test case for Listing view
        """

        client = await aiohttp_client(web_app)

        response = await client.get(f'api/feature/{feature_type}/')
        assert response.status == http.HTTPStatus.OK
        features = await response.json()
        for feature in features:
            if feature_type == 'global':
                assert feature['feature_type'] == FeatureTypes.GLOBAL.value
            elif feature_type == 'space':
                assert feature['feature_type'] == FeatureTypes.SPACE.value
            else:
                assert feature['feature_type'] == FeatureTypes.VENUE.value
