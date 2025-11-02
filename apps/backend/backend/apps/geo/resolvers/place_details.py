"""
backend.apps.geo.resolvers.place_details
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.geo.extractors.extracted_google_session_token import (
    ExtractedGoogleSessionToken,
)
from backend.apps.geo.extractors.extracted_places_ids import ExtractedPlaceId
from backend.apps.geo.signals.read import ReadPlaceInfo
from backend.apps.geo.stores.fetched_places_info import FetchedPlacesInfo
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _reading_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'extracted_google_session_token': ExtractedGoogleSessionToken(),
                'extracted_place_id': ExtractedPlaceId(),
                'fetched_places_info': FetchedPlacesInfo(request=request),
                'read_place_info': ReadPlaceInfo(),
            }
        )
        .with_relations(
            {
                'read_place_info': {
                    'fetched_places_info': [
                        'extracted_place_id',
                        'extracted_google_session_token',
                    ],
                },
            }
        )
    )


@Resolver('Query.get_place_info')
@ChainWrapper(read_only=True)
async def resolve_get_place_info(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver responsible for fetching the Google Maps place details by the provided place ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _reading_flow(conn, ctx).resolved(intro)
    return outro.response
