"""
backend.tests.label.test_resources
"""

import http

import pytest


class TestListing:
    """
    Test cases for Listing
    """

    @pytest.mark.asyncio
    async def test_list_labels(
        self,
        web_app,  # conftest fixture
        aiohttp_client,  # pytest fixture
    ):
        """
        Test case for Listing view
        """

        client = await aiohttp_client(web_app)

        response = await client.get('api/label/')
        assert response.status == http.HTTPStatus.OK
        labels = await response.json()
        for label in labels:
            assert label['label_id']
