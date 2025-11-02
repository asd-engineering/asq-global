"""
backend.apps.search.search.protocols
"""

from typing import Optional

from pydantic import Field
from pydantic.dataclasses import dataclass


@dataclass
class SearchClauseProtocol:
    """
    Condition for the `where` section in the geo query
    """

    distance: Optional[int]
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    latitude: Optional[float] = Field(None, ge=-90, le=90)
