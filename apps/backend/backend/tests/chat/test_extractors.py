"""
backend.tests.chat.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.chat.extractors.extracted_chat_event_name import (
    ExtractedChatEventName,
)
from backend.apps.chat.extractors.protocols import (
    ExtractedChatEventNameProtocol,
)
from backend.apps.chat.types import ChatMessageType
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedChatEventName:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('GET', '/')

        if test_case == 'event_name_in_input':
            req['input'] = {
                'event_name': ChatMessageType.DISPUTE.value,
            }

        context = {}

        if test_case == 'event_name_in_request':
            req['event_name'] = ChatMessageType.DISPUTE.value

        if test_case == 'event_name_in_context':
            context['event_name'] = str(ChatMessageType.DISPUTE.value)

        if test_case == 'invalid_event_name':
            req['event_name'] = 'INVALID_NAME'

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext(context)
        )

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('no_event_name_in_request', not_raises(Exception)),
            ('event_name_in_request', not_raises(Exception)),
            ('event_name_in_context', not_raises(Exception)),
            ('event_name_in_input', not_raises(Exception)),
            ('invalid_event_name', pytest.raises(ValidationError)),
        ],
    )
    async def test_extracted_chat_event_name(self, test_case, expected_error):
        extractor = ExtractedChatEventName()
        graph_intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(graph_intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()

            assert isinstance(result, ExtractedChatEventNameProtocol)
            assert bool(result.event_name) == (
                test_case not in ('no_event_name_in_request',)
            )
