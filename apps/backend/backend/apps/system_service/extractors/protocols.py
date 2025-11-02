"""
backend.apps.system_service.extractors.protocols
"""

from pydantic import PositiveInt
from pydantic.dataclasses import dataclass


@dataclass
class ExtractedSystemServiceIdProtocol:
    """
    Step-component output type
    """

    system_service_id: PositiveInt
