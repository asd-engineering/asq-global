"""
backend.apps.geo.resolvers.places_autocomplete
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.geo.extractors.extracted_google_session_token import (
    ExtractedGoogleSessionToken,
)
from backend.apps.geo.extractors.extracted_places_autocomplete_request import (
    ExtractedPlacesAutocompleteRequest,
)
from backend.apps.geo.signals.place_autocomplete import PlaceAutocompleteSignal
from backend.apps.geo.stores.suggested_autocomplete_places import (
    SuggestedAutocompletePlaces,
)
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
                'db_connected': DBConnector(connection),
                'extracted_google_session_token': ExtractedGoogleSessionToken(),
                'extracted_places_autocomplete_request': ExtractedPlacesAutocompleteRequest(),
                'place_autocomplete_signal': PlaceAutocompleteSignal(),
                'suggested_places': SuggestedAutocompletePlaces(
                    request=request
                ),
            }
        )
        .with_relations(
            {
                'place_autocomplete_signal': {
                    'suggested_places': [
                        'extracted_places_autocomplete_request',
                        'extracted_google_session_token',
                    ],
                },
            }
        )
    )


@Resolver('Query.places_autocomplete')
@ChainWrapper(read_only=True)
async def resolve_places_autocomplete(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver responsible for returning Place predictions given a textual search string and optional geographic bounds.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _reading_flow(conn, ctx).resolved(intro)
    return outro.response
