"""
backend.apps.cms.extractors.protocols
"""

from typing import Any, Dict

from pydantic.dataclasses import dataclass


@dataclass
class ExtractedCMSWebhookDataProtocol:
    """
    Step-component output type
    """

    cms_webhook_data: Dict[str, Any]
