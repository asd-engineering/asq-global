"""
backend.tests.rel_account_event.test_extractors
"""

import pytest
from aiohttp.test_utils import make_mocked_request

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.rel_account_event.extractors.extracted_user_notification_preferences import (
    ExtractedUserNotificationPreferences,
)
from backend.apps.rel_account_event.extractors.protocols import (
    ExtractedUserNotificationPreferencesProtocol,
)
from backend.apps.rel_account_event.validators.models import (
    UpdatedUserNotificationModel,
)
from backend.utils.graphql_request_context import GraphQLRequestContext


@pytest.mark.asyncio
class TestExtractedUserNotificationPreferences:
    @staticmethod
    def _get_graph_intro_protocol(test_case):
        req = make_mocked_request('POST', '/')

        if test_case == 'valid_request_input':
            req['input'] = [
                UpdatedUserNotificationModel(
                    event_id=1,
                    is_enabled=True,
                )
            ]

        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({})
        )

    @pytest.mark.parametrize(
        'test_case',
        [
            'valid_request_input',
            'no_input',
        ],
    )
    async def test_extracted_user_notification_preferences(
        self,
        test_case,
    ):
        extractor = ExtractedUserNotificationPreferences()

        intro_protocol = self._get_graph_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()
        result = await extractor.output()
        assert isinstance(result, ExtractedUserNotificationPreferencesProtocol)
        assert bool(result.notifications) == (
            test_case == 'valid_request_input'
        )
