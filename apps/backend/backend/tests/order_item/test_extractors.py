"""
backend.tests.order_item.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_coro, make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import IntroProtocol
from backend.apps.order_item.extractors.extracted_order_item_fields import (
    ExtractedOrderItemFields,
)
from backend.apps.order_item.extractors.protocols import (
    ExtractedOrderItemFieldsProtocol,
)
from backend.apps.order_item.types import OrderItemTypes
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest


@pytest.mark.asyncio
class TestExtractedOrderItemFields:
    _valid_items = {
        'order_items': [
            {
                'order_item_id': None,
                'reference_id': 2,
                'price': 20.0,
                'quantity': 1,
                'order_item_type': OrderItemTypes.CONFIGURATION,
                'order_item_description': None,
            },
            {
                'order_item_id': None,
                'reference_id': 15,
                'price': 20.0,
                'order_item_type': OrderItemTypes.SERVICE,
                'quantity': 2,
                'order_item_description': None,
            },
            {
                'order_item_id': None,
                'price': 15.0,
                'order_item_type': OrderItemTypes.CUSTOM,
                'quantity': 1,
                'order_item_description': 'X-mas tree',
            },
            {
                'order_item_id': None,
                'order_item_type': OrderItemTypes.SPACE,
                'quantity': 1,
                'reference_id': 5,
                'order_item_description': None,
            },
        ],
    }

    def _get_intro_protocol(
        self, has_order_items, valid_request_method, has_valid_quantity
    ):
        if not has_valid_quantity:
            self._valid_items['order_items'][0]['quantity'] = None

        def _json():
            return self._valid_items if has_order_items else {}

        if valid_request_method:
            req = make_mocked_request('POST', '/')
            req.json = make_mocked_coro(_json())
        else:
            req = make_mocked_request('GET', '/')
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'has_order_items,valid_request_method,expected_error,has_valid_quantity',
        [
            (True, True, not_raises(Exception), True),
            # has no order items provided
            (False, True, not_raises(Exception), True),
            # order items structure is not valid
            (True, True, pytest.raises(ValidationError), False),
            # not a POST request
            (True, False, pytest.raises(JsonBadRequest), True),
        ],
    )
    async def test_extracted_order_item_fields(
        self,
        has_order_items,
        valid_request_method,
        expected_error,
        has_valid_quantity,
    ):
        extractor = ExtractedOrderItemFields()

        intro_protocol = self._get_intro_protocol(
            has_order_items, valid_request_method, has_valid_quantity
        )
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()

            assert isinstance(result, ExtractedOrderItemFieldsProtocol)
            assert bool(result.order_item_fields) == has_order_items
