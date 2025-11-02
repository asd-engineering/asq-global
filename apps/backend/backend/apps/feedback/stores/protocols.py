"""
backend.apps.feedback.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.feedback.models import FeedbackModel


@dataclass(config=ArbitraryValidationConfig)
class FeedbacksProtocol:
    """
    Typify the output data of the step-component
    """

    feedbacks: List[FeedbackModel]
