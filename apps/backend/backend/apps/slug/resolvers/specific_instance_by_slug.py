"""
backend.apps.slug.resolvers.specific_instance_by_slug
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver, TypeResolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.account_id import AccountId
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.slug.extractors.extracted_slug_levels import (
    ExtractedSlugLevels,
)
from backend.apps.slug.validators.slug_levels import SlugLevels
from backend.apps.slug.validators.completed_instance_by_slug import (
    CompletedInstanceBySlug,
)
from backend.apps.slug.signals.read_by_slug import ReadBySlug
from backend.apps.space.stores.specific_space import SpecificSpaceBySlug
from backend.apps.venue.stores.specific_venue import SpecificVenueBySlug
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def instance_reading_flow_by_slug(connection: PoolConnectionProxy) -> Reflow:
    """
    Read the specific instance by slug
    """

    return (
        Reflow()
        .with_components(
            {
                'account_id': AccountId(),
                'completed_instance_by_slug': CompletedInstanceBySlug(),
                'db_connected': DBConnector(connection),
                'extracted_slug_levels': ExtractedSlugLevels(),
                'read': ReadBySlug(),
                'slug_levels': SlugLevels(),
                'specific_space_by_slug': SpecificSpaceBySlug(),
                'specific_venue_by_slug': SpecificVenueBySlug(),
            }
        )
        .with_relations(
            {
                'read': {
                    'completed_instance_by_slug': {
                        'specific_venue_by_slug': [
                            'db_connected',
                            {'slug_levels': 'extracted_slug_levels'},
                        ],
                        'specific_space_by_slug': [
                            'db_connected',
                            'account_id',
                            'slug_levels',
                        ],
                    }
                }
            }
        )
    )


@TypeResolver('SlugInstance')
def resolve_slug_instance(result, context, info, abstract_type):
    return 'Space' if result.get('space_id') else 'Venue'


@Resolver('Query.specific_instance_by_slug')
@ChainWrapper(read_only=True)
async def resolve_get_instance(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning objects by slug. Currently, it can be space or venue.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await instance_reading_flow_by_slug(conn).resolved(intro)
    return outro.response
