"""
backend.apps.search.filters.with_favorites_clause
"""

from typing import Optional

from buildpg import V
from buildpg.clauses import Join

from backend.apps.account.models import AccountModel
from backend.apps.search.extractors.protocols import ExtractedFiltersProtocol
from backend.apps.search.filters.protocols import FilterClauseProtocol
from backend.reflow import Flowable


class WithFavoritesClause(Flowable):
    """
    ExtractedFiltersProtocol -> ( WithFavoritesClause ) -> FilterClauseProtocol
    """

    # Inputs
    _filters: ExtractedFiltersProtocol

    async def output(self) -> FilterClauseProtocol:
        """
        Producing strongly typed output for other step-components
        """

        account: Optional[AccountModel] = self._request.get('account')
        account_id = account.account_id if account else None
        join_clause = None
        where_clause = None
        is_specified = False

        if not self._filters.filters.has_favorites_only or not account_id:
            return FilterClauseProtocol(
                join_clause=join_clause,
                where_clause=where_clause,
                is_specified=is_specified,
            )

        join_clause = Join(
            V('rel_account_favorite_space').as_('fs_'),
            (V('s.space_id') == V('fs_.space_id'))
            & (V('fs_.account_id') == account_id),
        )
        is_specified = True

        return FilterClauseProtocol(
            join_clause=join_clause,
            where_clause=where_clause,
            is_specified=is_specified,
        )
