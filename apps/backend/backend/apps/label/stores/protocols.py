"""
backend.apps.label.stores.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.label.models import LabelModel
from backend.apps.base.config import ArbitraryValidationConfig


@dataclass(config=ArbitraryValidationConfig)
class LabelsProtocol:
    """
    Typify the output data of the step-component
    """

    labels: List[LabelModel]
