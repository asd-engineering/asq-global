"""
backend.apps.calendar.mutations.get_extended_calendar_permissions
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
from backend.apps.calendar.stores.extended_calendar_permissions import (
    ExtendedCalendarPermissionsLink,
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


def _permissions_flow(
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
                'db_connected': DBConnector(connection),
                'extended_calendar_permissions_link': ExtendedCalendarPermissionsLink(),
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
                    # create link for extended calendar permissions
                    'extended_calendar_permissions_link': [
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


@Resolver('Mutation.get_extended_calendar_permissions')
@ChainWrapper(read_only=True)
async def get_extended_calendar_permissions(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of generating Cronofy link for obtaining extended permissions for selected calendar.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _permissions_flow(conn, ctx).resolved(intro)
    return outro.response
