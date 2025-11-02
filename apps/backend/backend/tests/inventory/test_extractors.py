"""
backend.tests.inventory.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.inventory.extractors.extracted_inventory_service import (
    ExtractedInventoryService,
)
from backend.apps.inventory.extractors.protocols import (
    ExtractedInventoryServiceProtocol,
)
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedInventoryServiceToUpdate:
    INVENTORY_SERVICE = {
        'price': 5.00,
        'vat_rate': 9,
        'is_enabled': True,
        'is_mandatory': True,
        'description': 'Description',
    }

    def _get_graph_intro_protocol(self, is_empty):
        req = make_mocked_request('POST', '/')

        req['venue_id'] = 1
        req['system_service_id'] = 1
        req['label_id'] = 1
        req['inventory_service'] = {} if is_empty else self.INVENTORY_SERVICE
        req['space_ids'] = [1, 2, 3]

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize('is_empty', [False, True])
    async def test_extracted_venue_service_to_update(self, is_empty):
        extractor = ExtractedInventoryService()

        intro_protocol = self._get_graph_intro_protocol(is_empty)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        result = await extractor.output()
        assert isinstance(result, ExtractedInventoryServiceProtocol)
        assert result.inventory_service_fields

        if not is_empty:
            assert result.inventory_service_fields.is_mandatory
