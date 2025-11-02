"""
backend.apps.search.filters.with_seats_clause
"""

from buildpg import V, funcs
from buildpg.clauses import Join

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithSeatsClause(Flowable):
    """
    ExtractedFiltersProtocol -> ( WithSeatsClause ) -> FilterClauseProtocol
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

        if self._filters.filters.attendees is None:
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        join_clause = Join(
            V('space_configuration').as_('sco_'),
            (V('s.space_id') == V('sco_.space_id')),
        )

        if self._filters.filters.attendees == 50:
            where_clause = (
                V('sco_.max_guests') >= self._filters.filters.attendees
            )
        else:
            where_clause = funcs.AND(
                V('sco_.min_guests') <= self._filters.filters.attendees,
                V('sco_.max_guests') >= self._filters.filters.attendees,
                V('sco_.max_guests') <= self._filters.filters.attendees + 10,
            )

        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
