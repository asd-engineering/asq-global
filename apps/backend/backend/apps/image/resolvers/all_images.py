"""
backend.apps.image.resolvers.all_images
"""

from typing import Any, Dict, Optional, Type, Union

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.image.signals.listed import Listed
from backend.apps.image.stores.all_images import AllImages
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space.models import SpaceModel
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.apps.venue.models import VenueModel
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext

MAPPING = {
    VenueModel: {'extractor': ExtractedVenueId},
    SpaceModel: {
        'extractor': ExtractedSpaceId,
        'is_graph': True,
    },
}


def listing_flow(
    connection: PoolConnectionProxy,
    entity: Union[Type[VenueModel], Type[SpaceModel]],
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_images': AllImages(),
                'db_connected': DBConnector(connection),
                'extracted_entity_id': MAPPING.get(entity).get('extractor')(),
                'listed': Listed(),
            }
        )
        .with_relations(
            {'listed': {'all_images': ['db_connected', 'extracted_entity_id']}}
        )
    )


@Resolver('Space.space_images')
@ChainWrapper(read_only=True)
async def resolve_all_space_images(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of fetching the space images.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await listing_flow(conn, SpaceModel).resolved(intro)
    return outro.response


@Resolver('Venue.venue_images')
@ChainWrapper(read_only=True)
async def resolve_all_venue_images(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning all venue images.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']
    outro = await listing_flow(conn, VenueModel).resolved(intro)
    return outro.response
