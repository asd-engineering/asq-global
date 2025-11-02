"""
backend.apps.search.filters.with_social_venue_clause
"""

from buildpg import V

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.apps.venue.types import VenueType
from backend.reflow import Flowable


class WithSocialVenueClause(Flowable):
    """
    ExtractedFiltersProtocol -> ( WithSocialVenueClause ) -> FilterClauseProtocol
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

        if self._filters.filters.is_social is None:
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        if self._filters.filters.is_social:
            where_clause = V('s.venue_type') == VenueType.SOCIAL.name
        else:
            where_clause = V('s.venue_type') != VenueType.SOCIAL.name
        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
