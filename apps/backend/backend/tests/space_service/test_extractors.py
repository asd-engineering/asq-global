"""
backend.tests.space_service.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.space_service.extractors.extracted_space_services import (
    ExtractedSpaceServices,
)
from backend.apps.space_service.extractors.protocols import (
    ExtractedSpaceServicesToCreateProtocol,
)
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class Extractors:
    _valid_service_fields = {
        'price': 25.0,
        'vat_rate': 21,
        'description': 'Description',
        'is_inventory_enabled': False,
        'is_enabled': False,
        'max_inventory': 5,
        'system_service_id': 5,
        'is_on_demand': False,
        'is_present_in_space': False,
    }
    _invalid_service_fields = {
        'price': 25,
        'vat_rate': 21.0,
        'system_service_id': 'sklhghalsjg',
        'is_present_in_space': 1,
    }

    def _get_intro_protocol(self, fake=False):
        req = make_mocked_request('POST', '/')
        fields = (
            self._invalid_service_fields
            if fake
            else self._valid_service_fields
        )
        req['objects'] = [fields]
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'is_fake,expected_error',
        [
            # Valid service fields
            (False, not_raises(ValidationError)),
            # Invalid service fields
            (True, pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_space_services(self, is_fake, expected_error):
        with expected_error:
            extractor = ExtractedSpaceServices()

            intro_protocol = self._get_intro_protocol(is_fake)
            extractor.input(intro_protocol)
            assert extractor.is_active()

            result = await extractor.output()
            assert isinstance(result, ExtractedSpaceServicesToCreateProtocol)
            assert result.space_service_fields
