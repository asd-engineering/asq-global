"""
backend.apps.search.filters.with_direct_booking_clause
"""

from buildpg import V

from backend.apps.space.types import SpaceBookingTypes
from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithDirectBookingClause(Flowable):
    """
    ExtractedFiltersProtocol -> ( WithDirectBookingClause ) -> FilterClauseProtocol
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

        if self._filters.filters.is_direct_booking is None:
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        if self._filters.filters.is_direct_booking is True:
            where_clause = (
                V('s.space_booking_type') == SpaceBookingTypes.DIRECT.name
            )
        else:
            where_clause = (
                V('s.space_booking_type') != SpaceBookingTypes.DIRECT.name
            )
        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
