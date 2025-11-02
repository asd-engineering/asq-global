"""
backend.tests.cms.test_extractors
"""

import hashlib
import hmac
import json

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro

from backend.apps.base.protocols import IntroProtocol
from backend.apps.cms.extractors.extracted_cms_webhook_data import (
    ExtractedCMSWebhookData,
)
from backend.apps.cms.extractors.protocols import (
    ExtractedCMSWebhookDataProtocol,
)
from backend.main import settings
from backend.tests.cms import MOCKED_WEBHOOK_DATA
from backend.tests.conftest import not_raises
from backend.utils.exceptions import JsonBadRequest


@pytest.mark.asyncio
class TestExtractedCMSWebhookData:
    @staticmethod
    def generate_signature(req_body, test_case):
        generated_signature = 'afsg2hawkghlajffk'

        if test_case == 'happy_path':
            generated_signature = hmac.new(
                key=settings.STORYBLOK_WEBHOOK_SECRET.encode(),
                msg=json.dumps(req_body).encode(),
                digestmod=hashlib.sha1,
            ).hexdigest()
        return generated_signature

    def _get_intro_protocol(self, test_case):
        def text_():
            return json.dumps(MOCKED_WEBHOOK_DATA)

        headers = {
            'Webhook-Signature': self.generate_signature(
                MOCKED_WEBHOOK_DATA, test_case
            )
        }
        req = make_mocked_request('POST', '/', headers=headers)
        req.text = make_mocked_coro(text_())
        return IntroProtocol(request=req)

    @pytest.mark.parametrize(
        'test_case,expected_error',
        [
            ('happy_path', not_raises(Exception)),
            ('invalid_signature', pytest.raises(JsonBadRequest)),
        ],
    )
    async def test_extracted_cms_webhook_data(self, test_case, expected_error):
        extractor = ExtractedCMSWebhookData()

        intro_protocol = self._get_intro_protocol(test_case)
        extractor.input(intro_protocol)
        assert extractor.is_active()

        with expected_error:
            result = await extractor.output()
            assert isinstance(result, ExtractedCMSWebhookDataProtocol)
            assert (
                result.cms_webhook_data['full_slug']
                == MOCKED_WEBHOOK_DATA['full_slug']
            )
