"""
backend.apps.extractors.protocols
"""

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass


@dataclass
class ExtractedLabelIdProtocol:
    """
    Typify the output data of the step-component
    """

    label_id: PositiveInt
