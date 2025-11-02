"""
backend.apps.event.validators.models
"""

import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, EmailStr, ConfigDict

from backend.apps.event.types import EmailRecordTypes


class EmailWebhookBodyModel(BaseModel):
    """
    Event model for the email webhook payload
    """

    model_config = ConfigDict(use_enum_values=True)

    MessageID: str
    Email: Optional[EmailStr] = None
    Recipient: Optional[EmailStr] = None
    Description: Optional[str] = None
    DeliveredAt: Optional[datetime.datetime] = None
    BouncedAt: Optional[datetime.datetime] = None
    Details: Optional[str] = None
    Tag: str
    ServerID: Optional[int] = None
    Metadata: Dict[str, Any]
    RecordType: EmailRecordTypes
    MessageStream: str
