"""
backend.apps.collection.resolvers.specific_collection
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_locale import ExtractedLocale
from backend.apps.collection.signals.read import Read
from backend.apps.collection.stores.specific_collection import (
    SpecificCollectionBySlug,
    SpecificCollectionByOrganisationId,
    SpecificUserOrganisationCollection,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.organisation.extractors.extracted_organisation_id import (
    ExtractedOrganisationId,
)
from backend.apps.slug.extractors.extracted_slug_levels import (
    ExtractedSlugLevels,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _reading_by_slug_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_locale': ExtractedLocale(),
                'extracted_slug': ExtractedSlugLevels(),
                'read': Read(),
                'specific_collection': SpecificCollectionBySlug(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_collection': [
                        'db_connected',
                        'extracted_slug',
                        'extracted_locale',
                    ]
                }
            }
        )
    )


@Resolver('Query.get_collection')
@ChainWrapper(read_only=True)
async def resolve_get_collection(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning organisation collection details by slug.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _reading_by_slug_flow(conn, ctx).resolved(intro)
    return outro.response


def _reading_by_id_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_locale': ExtractedLocale(),
                'extracted_organisation_id': ExtractedOrganisationId(),
                'read': Read(),
                'specific_collection': SpecificCollectionByOrganisationId(),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_collection': [
                        'db_connected',
                        'extracted_organisation_id',
                        'extracted_locale',
                    ]
                }
            }
        )
    )


@Resolver('Venue.collection')
@ChainWrapper(read_only=True)
async def resolve_venue_collection(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning organisation collection details by ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _reading_by_id_flow(conn, ctx).resolved(intro)
    return outro.response


def _reading_user_organisation_collection_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_locale': ExtractedLocale(),
                'read': Read(),
                'specific_collection': SpecificUserOrganisationCollection(
                    request=request
                ),
            }
        )
        .with_relations(
            {
                'read': {
                    'specific_collection': [
                        'db_connected',
                        'extracted_locale',
                    ]
                }
            }
        )
    )


@Resolver('Query.get_user_organisation_collection')
@ChainWrapper(read_only=True)
async def resolve_get_user_organisation_collection(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Optional[Dict[str, Any]]:
    """
    Resolver in charge of returning organisation collection details for the current user.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _reading_user_organisation_collection_flow(
        conn, ctx
    ).resolved(intro)
    return outro.response
