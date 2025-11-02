"""
backend.apps.calendar.resolvers.all_external_calendars
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.calendar.extractors.extracted_calendar_fields import (
    ExtractedCalendarRequestFields,
)
from backend.apps.calendar.signals.listed import Listed
from backend.apps.calendar.stores.all_calendars import (
    AllExternalCalendarsByProviderName,
)
from backend.apps.calendar.stores.calendar_client import CalendarClient
from backend.apps.calendar.stores.space_calendar_access import (
    SingleSpaceCalendarAccess,
)
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _user_calendars_listing_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_external_calendars': AllExternalCalendarsByProviderName(),
                'calendar_client': CalendarClient(request=request),
                'db_connected': DBConnector(connection),
                'extracted_calendar_fields': ExtractedCalendarRequestFields(),
                'listed': Listed(),
                'single_space_calendar_access': SingleSpaceCalendarAccess(
                    request=request
                ),
            }
        )
        .with_relations(
            {
                'listed': {
                    'all_external_calendars': [
                        {
                            'calendar_client': [
                                'db_connected',
                                'extracted_calendar_fields',
                                {
                                    'single_space_calendar_access': [
                                        'db_connected',
                                        'extracted_calendar_fields',
                                    ],
                                },
                                'extracted_calendar_fields',
                            ],
                        },
                        'extracted_calendar_fields',
                        'db_connected',
                    ]
                },
            }
        )
    )


@Resolver('Query.get_external_calendars_by_provider_name')
@ChainWrapper(read_only=True)
async def resolve_all_external_calendars(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning a list of external calendars for the user with provided ID.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _user_calendars_listing_flow(conn, ctx).resolved(intro)
    return outro.response
