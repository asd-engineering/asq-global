"""
backend.tests.configuration.test_resources
"""

import http

import pytest


class TestListing:
    """
    Test cases for Listing
    """

    @pytest.mark.asyncio
    async def test_list_configurations(
        self,
        web_app,  # conftest fixture
        aiohttp_client,  # pytest fixture
    ):
        """
        Test case for Listing view
        """

        client = await aiohttp_client(web_app)

        response = await client.get('api/configuration/')
        assert response.status == http.HTTPStatus.OK
        configurations = await response.json()
        for configuration in configurations:
            assert configuration['configuration_id']
