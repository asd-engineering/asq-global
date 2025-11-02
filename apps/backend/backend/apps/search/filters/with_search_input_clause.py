"""
backend.apps.search.filters.with_search_input_clause
"""

from buildpg import V, funcs, Func

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithSearchInputClause(Flowable):
    """
    ExtractedFiltersProtocol -> ( WithSearchInputClause ) -> FilterClauseProtocol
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

        if self._filters.filters.search is None:
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        search_input_escaped = f'%{self._filters.filters.search}%'

        # direct logic (checking if any column contains the search_input)
        direct_conditions = funcs.OR(
            V('s.internal_name').ilike(search_input_escaped),
            V('s.venue_name').ilike(search_input_escaped),
            V('s.city_name').ilike(search_input_escaped),
            V('s.region_name').ilike(search_input_escaped),
            Func(
                'similarity',
                V('s.internal_name'),
                self._filters.filters.search,
            )
            >= 0.5,
            Func('similarity', V('s.venue_name'), self._filters.filters.search)
            >= 0.5,
            Func('similarity', V('s.city_name'), self._filters.filters.search)
            >= 0.5,
            Func(
                'similarity', V('s.region_name'), self._filters.filters.search
            )
            >= 0.5,
        )
        where_clause = direct_conditions

        # TODO: implement reverse logic later if needed
        # reverse logic (checking if search_input contains any column)
        # reverse_conditions = funcs.OR(
        #     SqlBlock(
        #         RawDangerous(
        #             f"position(lower(s.internal_name) in '{self._filters.filters.search}') > 0"
        #         )
        #     ),
        #     SqlBlock(
        #         RawDangerous(
        #             f"position(lower(s.venue_name) in '{self._filters.filters.search}') > 0"
        #         )
        #     ),
        #     SqlBlock(
        #         RawDangerous(
        #             f"position(lower(s.city_name) in '{self._filters.filters.search}') > 0"
        #         )
        #     ),
        # )
        #
        # where_clause = funcs.OR(direct_conditions, reverse_conditions)
        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
