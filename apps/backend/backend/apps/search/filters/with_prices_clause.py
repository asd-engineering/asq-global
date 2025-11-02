"""
backend.apps.search.filters.with_prices_clause
"""

from buildpg import V, funcs

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithPricesClause(Flowable):
    """
    ExtractedFiltersProtocol -> ( WithPricesClause ) -> FilterClauseProtocol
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

        if not all(
            [self._filters.filters.price_from, self._filters.filters.price_to]
        ):
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        where_clause = funcs.AND(
            V('s.half_day_price') >= self._filters.filters.price_from,
            V('s.half_day_price') <= self._filters.filters.price_to,
        )
        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
