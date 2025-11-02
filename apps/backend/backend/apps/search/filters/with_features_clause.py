"""
backend.apps.search.filters.with_features_clause
"""

from buildpg import V
from buildpg import S
from buildpg import SqlBlock
from buildpg import Values
from buildpg import RawDangerous
from buildpg import Empty
from buildpg import clauses

from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithFeaturesClause(Flowable):
    """
    ExtractedFiltersProtocol -> ( WithFeaturesClause ) -> FilterClauseProtocol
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

        if not self._filters.filters.features:
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        _sub_query = SqlBlock(
            v1=Empty(),
            op=RawDangerous(' '),
            v2=(
                clauses.Select(V('space_id'))
                + clauses.From(
                    S(
                        RawDangerous(
                            '''(select
                                feature_id
                                ,	space_id
                            from venue_feature vf
                            join "space" s on s.venue_id = vf.venue_id
                            UNION
                            select
                                feature_id
                                ,	space_id
                            from  space_feature)'''
                        )
                    ).as_('vsf')
                )
                + clauses.Where(
                    V('feature_id').in_(
                        Values(*self._filters.filters.features)
                    )
                )
                + RawDangerous('group by space_id')
                + RawDangerous(
                    f'HAVING COUNT(DISTINCT vsf.feature_id) = {len(self._filters.filters.features)}'
                )
            ),
        )

        where_clause = SqlBlock(V('s.space_id').in_(_sub_query))
        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
