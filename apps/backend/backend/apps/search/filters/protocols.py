"""
backend.apps.venue.filters.protocols
"""

from typing import Optional, Union

from buildpg.clauses import Clauses, Join
from buildpg.logic import SqlBlock
from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig


@dataclass(config=ArbitraryValidationConfig)
class FilterClauseProtocol:
    """
    Condition for the `joins` and `where` query section
    """

    join_clause: Optional[Union[Join, Clauses]]
    where_clause: Optional[SqlBlock]
    is_specified: bool
