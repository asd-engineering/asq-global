"""
backend.apps.calendar.extractors.extracted_notification_details
"""

from backend.apps.base.protocols import IntroProtocol
from backend.apps.event.extractors.protocols import (
    ExtractedEmailWebhookDetailsProtocol,
)
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedEmailWebhookDetails(Flowable):
    """
    IntroProtocol -> (
        ExtractedEmailWebhookDetails
    ) -> ExtractedEmailWebhookDetailsProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedEmailWebhookDetailsProtocol:
        """
        Producing strongly typed output for other step-components.

        Webhook request example:
        {
            'MessageID': '2c843a0c-9827-40e9-9fa2-fffdb174d19d',
            'Recipient': 'alex@asq.global',
            'DeliveredAt': '2022-11-23T15:39:58Z',
            'Details': 'smtp;250 2.0.0 OK 1669217998 y23-20020a814b17000000b003af7361749csi1922519ywa.170 - gsmtp',
            'Tag': '',
            'ServerID': 5562367,
            'Metadata': {'task_queue_id': '41'},
            'RecordType': 'Delivery',
            'MessageStream': 'outbound'
        }
        """

        headers = self._intro.request.headers
        auth_header = headers.get('Bearer')
        if auth_header != settings.POSTMARK_WEBHOOK_SECRET:
            raise exceptions.ApiAccessError(
                entity=self.__class__.__name__,
                error_text='Access forbidden',
                error_type=exceptions.ErrorTypes.VALIDATION,
            )

        details = await self._intro.request.json()

        return ExtractedEmailWebhookDetailsProtocol(webhook_details=details)
