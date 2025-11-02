"""
backend.tests.category.test_stores
"""

import pytest

from backend.apps.category.stores.all_categories import AllCategories
from backend.apps.category.stores.protocols import CategoriesProtocol


@pytest.mark.asyncio
class TestAllCategories:
    async def test_all_categories(
        self,
        db_connected_protocol,  # conftest fixture
        mocked_aiohttp_request,  # conftest fixture
    ):
        all_categories = AllCategories(request=mocked_aiohttp_request)
        all_categories.input(db_connected_protocol)
        assert all_categories.is_active()

        result = await all_categories.output()
        assert isinstance(result, CategoriesProtocol)
        assert result.categories
