"""
backend.apps.search.filters.with_post_payment_clause
"""

from buildpg import V

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithPostPaymentClause(Flowable):
    """
    ExtractedFiltersProtocol -> ( WithPostPaymentClause ) -> FilterClauseProtocol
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

        if self._filters.filters.is_post_payment is None:
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        if self._filters.filters.is_post_payment:
            where_clause = V('s.is_afterpay_allowed').is_(V('true'))
        else:
            where_clause = V('s.is_afterpay_allowed').is_(V('false'))
        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
