"""
backend.tests.system_service.test_extractors
"""

import pytest
from pydantic import ValidationError
from aiohttp.test_utils import make_mocked_request

from backend.tests.conftest import not_raises
from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.system_service.extractors.extracted_system_service_id import (
    ExtractedSystemServiceId,
)
from backend.apps.system_service.extractors.protocols import (
    ExtractedSystemServiceIdProtocol,
)
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedSystemServiceId:
    @pytest.mark.parametrize(
        'system_service_id,is_in_context,expected_error',
        [
            (
                1,
                False,
                not_raises(ValidationError),
            ),
            (
                1,
                True,
                not_raises(ValidationError),
            ),
            (
                'one',
                False,
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_output(
        self, system_service_id, is_in_context, expected_error
    ):
        with expected_error:
            extractor = ExtractedSystemServiceId()

            intro_protocol = self._graph_intro_protocol(
                system_service_id, is_in_context
            )
            extractor.input(intro_protocol)
            assert extractor.is_active()
            result = await extractor.output()

            assert isinstance(result, ExtractedSystemServiceIdProtocol)
            assert hasattr(result, 'system_service_id')
            assert result.system_service_id == system_service_id

    @staticmethod
    def _graph_intro_protocol(system_service_id, is_in_context):
        req = make_mocked_request('POST', '/')

        if is_in_context:
            context = {'system_service_id': system_service_id}
        else:
            req['system_service_id'] = system_service_id
            context = {}

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )
