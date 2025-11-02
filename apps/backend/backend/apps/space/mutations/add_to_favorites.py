"""
backend.apps.space.mutations.add_to_favorites
"""

from typing import Any, Dict, Optional

from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.account_id import AccountId
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space.signals.favored import Favored
from backend.apps.space.stores.favored_space import FavoredSpace
from backend.reflow import Reflow


def favoring_flow(connection) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'favored': Favored(),
                'favored_space': FavoredSpace(),
                'db_connected': DBConnector(connection),
                'account_id': AccountId(),
                'extracted_space_id': ExtractedSpaceId(),
            }
        )
        .with_relations(
            {
                'favored': {
                    'favored_space': [
                        'db_connected',
                        'account_id',
                        'extracted_space_id',
                    ]
                }
            }
        )
    )


@Resolver('Mutation.favor_space')
@ChainWrapper
async def favor_space(
    parent: Optional[Any],
    args: Any,
    ctx: Dict[str, Any],
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of adding space to favorites
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await favoring_flow(conn).resolved(intro)
    return outro.response
