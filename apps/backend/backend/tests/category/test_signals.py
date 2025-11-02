"""
backend.tests.category.test_signals
"""

import pytest
from aiohttp import web

from backend.apps.base.protocols import OutroProtocol
from backend.apps.category.models import CategoryModel
from backend.apps.category.signals.listed import Listed
from backend.apps.category.stores.protocols import CategoriesProtocol


@pytest.mark.asyncio
class TestListed:
    @staticmethod
    def _get_all_categories_protocol():
        category = {
            'category_id': 1,
            'category_name': 'Name',
            'category_description': None,
            'category_json': None,
        }
        category = CategoryModel.model_validate(category)
        return CategoriesProtocol(categories=[category])

    async def test_input_success(self):
        listed = Listed()
        listed.input(self._get_all_categories_protocol())
        result = await listed.output()
        assert isinstance(result, OutroProtocol)
        assert isinstance(result.response, web.Response)
        assert result.is_ready
