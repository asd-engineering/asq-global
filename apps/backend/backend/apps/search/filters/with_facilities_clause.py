"""
backend.apps.search.filters.with_facilities_clause
"""

from buildpg import clauses
from buildpg import Empty
from buildpg import RawDangerous
from buildpg import SqlBlock
from buildpg import V
from buildpg import Values

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithFacilitiesClause(Flowable):
    """
    ExtractedFiltersProtocol -> ( WithFacilitiesClause ) -> FilterClauseProtocol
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

        if not self._filters.filters.facilities:
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        _sub_query = SqlBlock(
            v1=Empty(),
            op=RawDangerous(' '),
            v2=(
                clauses.Select(V('vs.venue_id'))
                + clauses.From(V('venue_service').as_('vs'))
                + clauses.Where(
                    V('vs.system_service_id').in_(
                        Values(*self._filters.filters.facilities)
                    )
                )
                + RawDangerous('group by vs.venue_id')
                + RawDangerous(
                    f'HAVING COUNT(DISTINCT vs.system_service_id) = {len(self._filters.filters.facilities)}'
                )
            ),
        )

        where_clause = SqlBlock(V('s.venue_id').in_(_sub_query))
        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
