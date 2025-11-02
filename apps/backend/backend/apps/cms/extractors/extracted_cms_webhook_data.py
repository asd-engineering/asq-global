"""
backend.apps.cms.extractors.extracted_cms_webhook_data
"""

import hashlib
import hmac
import json

from backend.apps.base.protocols import IntroProtocol
from backend.apps.cms.extractors.protocols import (
    ExtractedCMSWebhookDataProtocol,
)
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedCMSWebhookData(Flowable):
    """
    IntroProtocol -> ( ExtractedCMSWebhookData ) -> ExtractedCMSWebhookDataProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedCMSWebhookDataProtocol:
        """
        Producing strongly typed output for other step-components

        {
            'text': 'The user admin@asq.global published the Story Home (home)\n'
                    'https://app.storyblok.com/#/me/spaces/114930/stories/0/0/50944489',
            'action': 'published',
            'space_id': 114930,
            'story_id': 50944489,
            'full_slug': 'home',
            'full_slug__i18n__en': 'en/home'
        }
        """

        headers = self._intro.request.headers
        webhook_signature_header = headers.get('Webhook-Signature', '')

        try:
            raw_request_body = await self._intro.request.text()
            request_body = json.loads(raw_request_body)

            generated_signature = hmac.new(
                key=settings.STORYBLOK_WEBHOOK_SECRET.encode(),
                msg=raw_request_body.encode(),
                digestmod=hashlib.sha1,
            ).hexdigest()

            if generated_signature != webhook_signature_header:
                raise TypeError('Invalid webhook signature')
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return ExtractedCMSWebhookDataProtocol(
                cms_webhook_data=request_body
            )
