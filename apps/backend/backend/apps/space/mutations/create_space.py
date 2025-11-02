"""
backend.apps.space.mutations.create_space
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.analytics.stores.analytics_webhook import AnalyticsWebhook
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_fields import (
    ExtractedSpaceFields,
)
from backend.apps.space.signals.created import Created
from backend.apps.space.stores.created_space import CreatedSpace
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def creating_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'analytics_webhook': AnalyticsWebhook(request=request),
                'created': Created(),
                'created_space': CreatedSpace(),
                'db_connected': DBConnector(connection),
                'extracted_space_fields': ExtractedSpaceFields(),
                'extracted_venue_id': ExtractedVenueId(),
            }
        )
        .with_relations(
            {
                'created': {
                    'created_space': [
                        'db_connected',
                        'extracted_space_fields',
                        'extracted_venue_id',
                    ],
                    'analytics_webhook': [
                        'created_space',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.create_space')
@ChainWrapper
async def create_space(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of creating a new space.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await creating_flow(conn, ctx).resolved(intro)

    # put space_id and venue_id into the context to share with other mutations in chain
    ctx['space_id'] = outro.response.get('space_id')
    ctx['venue_id'] = outro.response.get('venue_id')
    return outro.response
