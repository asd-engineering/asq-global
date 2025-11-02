"""
backend.apps.space.mutations.remove_from_favorites
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.account_id import AccountId
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space.stores.removed_favorite_space import (
    RemovedFavoriteSpace,
)
from backend.reflow import Reflow


def favorites_removing_flow(connection) -> Reflow:
    """
    Constructing sequence of step-components
    """
    return (
        Reflow()
        .with_components(
            {
                'removed_favorite_space': RemovedFavoriteSpace(),
                'db_connected': DBConnector(connection),
                'account_id': AccountId(),
                'extracted_space_id': ExtractedSpaceId(),
            }
        )
        .with_relations(
            {
                # no signal is operating in the flow
                # the empty response is being returned from the store components directly
                'removed_favorite_space': [
                    'db_connected',
                    'account_id',
                    'extracted_space_id',
                ]
            }
        )
    )


@Resolver('Mutation.remove_space_from_favorites')
@ChainWrapper
async def remove_space_from_favorites(
    parent: Optional[Any],
    args: Any,
    ctx: Dict[str, Any],
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of removing space from favorites
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await favorites_removing_flow(conn).resolved(intro)
    return outro.response
