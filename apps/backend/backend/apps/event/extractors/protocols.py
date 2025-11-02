"""
backend.apps.event.extractors.protocols
"""

from typing import List

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.event.validators.models import EmailWebhookBodyModel


@dataclass
class ExtractedEventNotificationIdProtocol:
    """
    Step-component output data type
    """

    event_notification_id: PositiveInt


@dataclass
class ExtractedEventNotificationIdsProtocol:
    """
    Step-component output data type
    """

    event_notification_ids: List[PositiveInt]


@dataclass
class ExtractedEmailWebhookDetailsProtocol:
    """
    Step-component output data type
    """

    webhook_details: EmailWebhookBodyModel
