"""
backend.apps.calendar.mutations.unlink_calendar
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.calendar.extractors.extracted_calendar_fields import (
    ExtractedCalendarRequestFields,
)
from backend.apps.calendar.signals.unlinked import Unlinked
from backend.apps.calendar.stores.removed_availability_calendar_reference import (
    RemovedAvailabilityCalendarReference,
)
from backend.apps.calendar.stores.unlinked_calendar import UnlinkedCalendar
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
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
                'db_connected': DBConnector(connection),
                'extracted_calendar_request_fields': ExtractedCalendarRequestFields(),
                'removed_availability_calendar_reference': RemovedAvailabilityCalendarReference(),
                'unlinked': Unlinked(),
                'unlinked_calendar': UnlinkedCalendar(request=request),
            }
        )
        .with_relations(
            {
                'unlinked': {
                    # unlink external calendar from space calendar
                    'unlinked_calendar': [
                        'db_connected',
                        'extracted_calendar_request_fields',
                    ],
                    # optionally remove availability slots imported from the external calendar
                    'removed_availability_calendar_reference': [
                        'db_connected',
                        'extracted_calendar_request_fields',
                        'unlinked_calendar',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.unlink_calendar')
@ChainWrapper
async def unlink_calendar(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of removing the calendar synchronization.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _creating_flow(conn, ctx).resolved(intro)
    return outro.response
