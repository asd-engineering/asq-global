"""
backend.tests.event.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol, IntroProtocol
from backend.apps.event.extractors.extracted_email_webhook_details import (
    ExtractedEmailWebhookDetails,
)
from backend.apps.event.extractors.extracted_event_notification_id import (
    ExtractedEventNotificationId,
)
from backend.apps.event.extractors.protocols import (
    ExtractedEventNotificationIdProtocol,
    ExtractedEmailWebhookDetailsProtocol,
)
from backend.main.settings import settings
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext
from backend.utils.exceptions import ApiAccessError


@pytest.mark.asyncio
class TestExtractors:
    @staticmethod
    def _get_graph_intro_protocol(fields=None):
        req = make_mocked_request('GET', '/')
        req['event_notification_id'] = fields.get('event_notification_id')
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'extractor_class,intro_func,fields,expected_error',
        [
            (
                ExtractedEventNotificationId,
                '_get_graph_intro_protocol',
                {'event_notification_id': 1},
                not_raises(ValidationError),
            ),
            (
                ExtractedEventNotificationId,
                '_get_graph_intro_protocol',
                {},
                pytest.raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_event_id(
        self,
        extractor_class,
        intro_func,
        fields,
        expected_error,
    ):
        with expected_error:
            extractor = extractor_class()

            intro_protocol = getattr(self, intro_func)(fields)
            extractor.input(intro_protocol)
            assert extractor.is_active()
            result = await extractor.output()
            assert isinstance(result, ExtractedEventNotificationIdProtocol)


@pytest.mark.asyncio
class TestExtractedEmailWebhookDetails:
    @staticmethod
    def _get_intro_protocol(test_case):
        def json_():
            return {
                'MessageID': '2c843a0c-9827-40e9-9fa2-fffdb174d19d',
                'Recipient': 'alex@asq.global',
                'DeliveredAt': '2022-11-23T15:39:58Z',
                'Details': 'smtp;250 2.0.0 OK 1669217998 y23-20020a814b17000000b003af7361749csi1922519ywa.170 - gsmtp',
                'Tag': '',
                'ServerID': 5562367,
                'Metadata': {'task_queue_id': '41'},
                'RecordType': 'Delivery',
                'MessageStream': 'outbound',
            }

        headers = {}
        if test_case == 'wrong_bearer_token':
            headers['Bearer'] = 'some_wrong_token'
        elif test_case == 'valid_bearer_token':
            headers['Bearer'] = settings.POSTMARK_WEBHOOK_SECRET

        req = make_mocked_request('POST', '/', headers=headers)
        req.json = make_mocked_coro(json_())

        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('no_headers_provided', pytest.raises(ApiAccessError)),
            ('wrong_bearer_token', pytest.raises(ApiAccessError)),
            ('valid_bearer_token', not_raises(Exception)),
        ],
    )
    async def test_extracted_email_webhook_details(
        self,
        test_case,
        expected_error,
    ):
        extractor = ExtractedEmailWebhookDetails()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedEmailWebhookDetailsProtocol)
            assert result.webhook_details
