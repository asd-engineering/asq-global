"""
backend.apps.booking.mutations.booking_delete
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.signals.read import Read
from backend.apps.booking.stores.deleted_draft_booking import (
    DeletedDraftBooking,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def deleting_flow(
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
                'deleted_booking': DeletedDraftBooking(request=request),
                'extracted_booking_id': ExtractedBookingId(),
                'read': Read(),
            }
        )
        .with_relations(
            {
                'read': {
                    # mark booking as deleted
                    'deleted_booking': [
                        'db_connected',
                        'extracted_booking_id',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.draft_booking_delete')
@ChainWrapper
async def draft_booking_delete(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of setting `is_deleted` flag of the draft booking
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await deleting_flow(conn, ctx).resolved(intro)
    return outro.response
