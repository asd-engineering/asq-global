"""
backend.tests.cms.test_resources
"""

import hashlib
import hmac
import http
import json

import pytest

from backend.main import settings
from backend.tests.cms import MOCKED_WEBHOOK_DATA
from backend.tests.conftest import MockResponse
from backend.utils.requests_mocks import STORYBLOK_HOW_TO_ARTICLES_RESPONSE


class TestCMSWebhook:
    @pytest.mark.asyncio
    async def test_cms_webhook(
        self,
        web_app,  # conftest fixture
        mocker,  # conftest fixture
        aiohttp_client,  # pytest fixture
    ):
        client = await aiohttp_client(web_app)

        generated_signature = hmac.new(
            key=settings.STORYBLOK_WEBHOOK_SECRET.encode(),
            msg=json.dumps(MOCKED_WEBHOOK_DATA).encode(),
            digestmod=hashlib.sha1,
        ).hexdigest()

        # mock Storyblok API call
        mocked_api_call_response = MockResponse(
            json.dumps(
                {'story': STORYBLOK_HOW_TO_ARTICLES_RESPONSE['stories'][0]}
            ),
            200,
        )
        mocker.patch(
            'aiohttp.ClientSession.get',
            return_value=mocked_api_call_response,
        )

        response = await client.post(
            'api/cms/',
            json=MOCKED_WEBHOOK_DATA,
            headers={
                'Webhook-Signature': generated_signature,
            },
        )
        assert response.status == http.HTTPStatus.OK
