"""
backend.apps.calendar.mutations.get_auth_code_link
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId,
)
from backend.apps.calendar.extractors.extracted_calendar_fields import (
    ExtractedCalendarRequestFields,
)
from backend.apps.calendar.signals.created import CreatedAuthCodeLinkSignal
from backend.apps.calendar.stores.calendar_client import CalendarClient
from backend.apps.calendar.stores.created_auth_code_link import (
    CreatedAuthCodeLink,
)
from backend.apps.calendar.stores.space_calendar_access import (
    SingleSpaceCalendarAccess,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.apps.space.stores.specific_space import SpecificSpaceById
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _creating_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'calendar_client': CalendarClient(request=request),
                'created': CreatedAuthCodeLinkSignal(),
                'created_auth_code_link': CreatedAuthCodeLink(),
                'db_connected': DBConnector(connection),
                'extracted_account_id': ExtractedAccountId(),
                'extracted_calendar_fields': ExtractedCalendarRequestFields(),
                'extracted_space_id': ExtractedSpaceId(),
                'single_space_calendar_access': SingleSpaceCalendarAccess(
                    request=request
                ),
                'specific_space': SpecificSpaceById(),
            }
        )
        .with_relations(
            {
                'created': {
                    # create calendar auth code link
                    'created_auth_code_link': [
                        'extracted_calendar_fields',
                        {
                            # calendar client init
                            'calendar_client': [
                                'db_connected',
                                {
                                    'single_space_calendar_access': [
                                        'db_connected',
                                        'extracted_calendar_fields',
                                    ],
                                },
                                'extracted_calendar_fields',
                            ],
                            # get space object
                            'specific_space': [
                                'db_connected',
                                'extracted_account_id',
                                'extracted_space_id',
                            ],
                        },
                    ],
                }
            }
        )
    )


@Resolver('Mutation.get_calendar_auth_code_link')
@ChainWrapper(read_only=True)
async def get_calendar_auth_code_link(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of generating Cronofy link for obtaining the auth code.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _creating_flow(conn, ctx).resolved(intro)
    return outro.response
