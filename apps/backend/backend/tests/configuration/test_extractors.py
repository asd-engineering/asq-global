"""
backend.tests.configuration.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_coro, make_mocked_request

from backend.apps.base.protocols import IntroProtocol
from backend.apps.configuration.extractors.extracted_configuration_ids_to_delete import (
    ExtractedConfigurationIdsToDelete,
)
from backend.apps.configuration.extractors.protocols import (
    ExtractedConfigurationIdsToDeleteProtocol,
)


@pytest.mark.asyncio
class TestExtractedConfigurationIdsToDelete:
    @staticmethod
    def _get_intro_protocol(is_fake):
        def json_():
            return {} if is_fake else {'configuration_ids_to_delete': [1, 2]}

        req = make_mocked_request(method='POST', path='')
        req.json = make_mocked_coro(json_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'is_fake,expected_length',
        [
            # Valid intro
            (False, 2),
            # Invalid intro
            (True, 0),
        ],
    )
    async def test_output_success(self, is_fake, expected_length):
        extracted = ExtractedConfigurationIdsToDelete()
        intro_protocol = self._get_intro_protocol(is_fake)
        extracted.input(intro_protocol)

        result = await extracted.output()
        assert isinstance(result, ExtractedConfigurationIdsToDeleteProtocol)
        assert len(result.configuration_ids_to_delete) == expected_length
