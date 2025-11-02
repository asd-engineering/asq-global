"""
backend.tests.system_service.test_resources
"""

import http

import pytest


class TestListing:
    """
    Test cases for Listing
    """

    @pytest.mark.parametrize(
        'service_type',
        [
            'space',
            'venue',
        ],
    )
    @pytest.mark.asyncio
    async def test_list_system_services(
        self,
        web_app,  # conftest fixture
        aiohttp_client,  # pytest fixture
        service_type,
    ):
        """
        Test case for Listing view
        """

        client = await aiohttp_client(web_app)

        response = await client.get(f'api/service/{service_type}/')
        assert response.status == http.HTTPStatus.OK
        services = await response.json()
        for service in services:
            assert service['is_venue'] == (service_type == 'venue')
            assert service['is_space'] == (service_type == 'space')
