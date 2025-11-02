"""
backend.tests.category.test_resources
"""

import http

import pytest


class TestListing:
    """
    Test cases for Listing
    """

    @pytest.mark.asyncio
    async def test_list_categories(
        self,
        web_app,  # conftest fixture
        aiohttp_client,  # pytest fixture
    ):
        """
        Test case for Listing view
        """

        client = await aiohttp_client(web_app)

        response = await client.get('api/category/')
        assert response.status == http.HTTPStatus.OK
        categories = await response.json()
        for category in categories:
            assert category['category_id']
