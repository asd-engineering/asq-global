"""
backend.apps.space.mutations.space_availability
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.calendar.stores.all_calendars import AllCalendarsBySpaceIds
from backend.apps.calendar.stores.calendar_client import CalendarClients
from backend.apps.calendar.stores.created_calendar_event import (
    AvailabilityToMultipleCalendars,
)
from backend.apps.calendar.stores.space_calendar_access import (
    MultipleSpaceCalendarAccess,
)
from backend.apps.space.extractors.extracted_spaces_availability_fields import (
    ExtractedSpacesAvailabilityFields,
)
from backend.apps.space.signals.listed_spaces_availability import (
    ListedSpacesAvailability,
)
from backend.apps.space.stores.spaces_availability import SpacesAvailability
from backend.apps.space.validators.prepared_slots import PreparedSlots
from backend.apps.space.validators.valid_working_slots import ValidWorkingSlots
from backend.reflow import Reflow
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.utils.graphql_request_context import GraphQLRequestContext


def manage_availability_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_calendars_by_space_ids': AllCalendarsBySpaceIds(),
                'availability_to_multiple_calendars': AvailabilityToMultipleCalendars(),
                'calendar_clients': CalendarClients(),
                'db_connected': DBConnector(connection),
                'extracted_spaces_availability_fields': ExtractedSpacesAvailabilityFields(),
                'listed': ListedSpacesAvailability(),
                'multiple_space_calendar_access': MultipleSpaceCalendarAccess(),
                'prepared_slots': PreparedSlots(),
                'spaces_availability': SpacesAvailability(),
                'valid_working_slots': ValidWorkingSlots(),
            }
        )
        .with_relations(
            {
                'listed': {
                    'spaces_availability': [
                        'db_connected',
                        'extracted_spaces_availability_fields',
                        {
                            'valid_working_slots': [
                                'db_connected',
                                'extracted_spaces_availability_fields',
                                {
                                    'prepared_slots': [
                                        'db_connected',
                                        'extracted_spaces_availability_fields',
                                    ]
                                },
                            ]
                        },
                    ],
                    # push availability events to all related external synchronized calendars
                    'availability_to_multiple_calendars': [
                        'spaces_availability',
                        {
                            # initialize calendar clients
                            'calendar_clients': [
                                'db_connected',
                                {
                                    # get all synchronized calendars related to the spaces involved
                                    'all_calendars_by_space_ids': [
                                        'spaces_availability',
                                        'db_connected',
                                    ],
                                    # get access tokens to all related calendars
                                    'multiple_space_calendar_access': [
                                        'db_connected',
                                        'spaces_availability',
                                    ],
                                },
                            ],
                        },
                        'all_calendars_by_space_ids',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.manage_spaces_availability')
@ChainWrapper
async def manage_spaces_availability(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of adding spaces availability information
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await manage_availability_flow(conn, ctx).resolved(intro)
    return outro.response
