"""
backend.apps.search.filters.with_configurations_clause
"""

from buildpg import V, Values
from buildpg.clauses import Join

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithConfigurationsClause(Flowable):
    """
    ExtractedFiltersProtocol -> (
        WithConfigurationsClause
    ) -> FilterClauseProtocol
    """

    # Inputs
    _filters: ExtractedFiltersProtocol

    async def output(self) -> FilterClauseProtocol:
        """
        Producing strongly typed output for other step-components
        """

        join_clause = None
        where_clause = None
        is_specified = False

        if not self._filters.filters.configurations:
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        join_clause = Join(
            V('space_configuration').as_('sco'),
            V('s.space_id') == V('sco.space_id'),
        )
        where_clause = V('sco.configuration_id').in_(
            Values(*self._filters.filters.configurations)
        )
        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
