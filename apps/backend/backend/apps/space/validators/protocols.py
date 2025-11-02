"""
backend.apps.space.validators.protocols
"""

from typing import List

from pydantic.dataclasses import dataclass

from backend.apps.space.models import PreparedSlotsModel


@dataclass
class PreparedSlotsProtocol:
    """
    Step-component output data type
    """

    prepared_slots: List[PreparedSlotsModel]
    space_availability_ids: List[int]


@dataclass
class AllowedDeletedSpaceProtocol:
    """
    Step-component output data type
    """

    is_allowed: bool
