"""
backend.apps.search.filters.with_collection_filter_clause
"""

from buildpg import V

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithCollectionClause(Flowable):
    """
    ExtractedFiltersProtocol -> ( WithCollectionClause ) -> FilterClauseProtocol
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

        if not self._filters.filters.collection_slug:
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        where_clause = (
            V('s.space_collection_slug')
            == self._filters.filters.collection_slug
        )
        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
