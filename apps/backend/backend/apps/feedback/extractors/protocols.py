"""
backend.apps.feedback.extractors.protocols
"""

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass

from backend.apps.feedback.validators.models import (
    FeedbackFieldsModel,
    FeedbackUpdateFieldsModel,
)


@dataclass
class ExtractedFeedbackIdProtocol:
    """
    Step-component output type
    """

    feedback_id: PositiveInt


@dataclass
class ExtractedFeedbackFieldsProtocol:
    """
    Step-component output type
    """

    feedback_fields: FeedbackFieldsModel


@dataclass
class ExtractedFeedbackUpdateFieldsProtocol:
    """
    Step-component output type
    """

    feedback_fields: FeedbackUpdateFieldsModel
