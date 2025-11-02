"""
backend.tests.space_category.test_signals
"""

import pytest

from backend.apps.base.protocols import (
    GraphOutroProtocol,
)
from backend.apps.space_category.models import SpaceCategoryModel
from backend.apps.space_category.signals.bulk_created import BulkCreated
from backend.apps.space_category.signals.listed import Listed
from backend.apps.space_category.stores.protocols import (
    SpaceCategoriesProtocol,
)


@pytest.mark.asyncio
class TestSignals:
    _record = {
        'space_id': 1,
        'category_id': 1,
        'has_mandatory': True,
        'category_name': 'Name',
        'category_description': None,
        'category_json': {
            'mandatory_facilities': [1, 2],
            'recommended_facilities': [3, 4],
        },
    }

    def _get_space_categories_protocol(self):
        return SpaceCategoriesProtocol(
            space_categories=[SpaceCategoryModel(**self._record)]
        )

    @pytest.mark.parametrize(
        'signal_class,protocol_func,expected_output_protocol',
        [
            (
                BulkCreated,
                '_get_space_categories_protocol',
                GraphOutroProtocol,
            ),
            (
                Listed,
                '_get_space_categories_protocol',
                GraphOutroProtocol,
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
        assert hasattr(result, 'is_ready')
        assert result.is_ready
