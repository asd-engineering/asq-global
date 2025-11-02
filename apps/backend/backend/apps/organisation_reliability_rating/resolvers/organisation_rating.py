"""
backend.apps.organisation_reliability_rating.resolvers.organisation_rating
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.organisation_reliability_rating.signals.read import Read
from backend.apps.organisation_reliability_rating.stores.specific_organisation_rating import (
    SpecificOrganisationRatingBySpaceId,
    SpecificOrganisationRatingByVenueId,
)
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.venue.extractors.extracted_venue_id import ExtractedVenueId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _organisation_rating_reading_flow(
    connection: PoolConnectionProxy,
    is_space: bool = False,
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_space_id': ExtractedSpaceId(),
                'extracted_venue_id': ExtractedVenueId(),
                'read': Read(),
                'specific_organisation_rating': SpecificOrganisationRatingBySpaceId()
                if is_space
                else SpecificOrganisationRatingByVenueId(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_organisation_rating': [
                        'db_connected',
                        'extracted_space_id'
                        if is_space
                        else 'extracted_venue_id',
                    ]
                },
            }
        )
    )


@Resolver('Space.organisation_rating')
@ChainWrapper(read_only=True)
async def resolve_space_organisation_rating(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning the organisation rating of the specified space.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _organisation_rating_reading_flow(
        conn, is_space=True
    ).resolved(intro)
    return outro.response


@Resolver('Venue.organisation_rating')
@ChainWrapper(read_only=True)
async def resolve_venue_organisation_rating(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning the organisation rating of the specified venue.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _organisation_rating_reading_flow(
        conn, is_space=False
    ).resolved(intro)
    return outro.response
