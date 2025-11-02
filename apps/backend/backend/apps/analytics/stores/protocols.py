"""
backend.apps.analytics.stores.protocols
"""

from typing import Any, Dict

from pydantic.dataclasses import dataclass


@dataclass
class AnalyticsWebhookProtocol:
    """
    Step-component output data type
    """

    analytics_data: Dict[str, Any]
