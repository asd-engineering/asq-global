"""
backend.apps.search.filters.with_filters_clause
"""

from typing import Any, Union

from buildpg import V, SqlBlock
from buildpg.clauses import Clauses, Join

from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithFiltersClause(Flowable):
    """
    FilterClauseProtocol -> ( WithFiltersClause ) -> FilterClauseProtocol
    """

    # Inputs
    _filter: FilterClauseProtocol

    # States
    _join_clause: Union[Join, Clauses]  # collected clause for the join section
    _where_clause: Union[V, SqlBlock]  # collected clause for the where section

    def input(self, data: Any) -> None:
        """
        Accepting strongly typed input for the step-component
        """

        super().input(data)

        if self.is_active() and self._filter.is_specified:
            if self._filter.join_clause is not None:
                if hasattr(self, '_join_clause'):
                    self._join_clause += self._filter.join_clause
                else:
                    self._join_clause = self._filter.join_clause

            if self._filter.where_clause is not None:
                if hasattr(self, '_where_clause'):
                    self._where_clause &= self._filter.where_clause
                else:
                    self._where_clause = self._filter.where_clause

    async def output(self) -> FilterClauseProtocol:
        """
        Producing strongly typed output for other step-components
        """

        return FilterClauseProtocol(
            join_clause=getattr(self, '_join_clause', None),
            where_clause=getattr(self, '_where_clause', None),
            is_specified=(
                hasattr(self, '_join_clause') or hasattr(self, '_where_clause')
            ),
        )
