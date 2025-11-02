"""
backend.apps.inventory.resolvers.space_service_balance
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.extractors.extracted_pagination import (
    ExtractedPagination,
)
from backend.apps.booking.extractors.extracted_booking_edit_mode import (
    ExtractedBookingEditMode,
)
from backend.apps.booking.extractors.extracted_booking_timeslots import (
    ExtractedBookingTimeslots,
)
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.inventory.signals.space_service_balance_listed import (
    SpaceServiceBalanceListed,
)
from backend.apps.inventory.stores.space_service_balance import (
    SpaceServiceBalance,
)
from backend.apps.space.extractors.extracted_space_id import ExtractedSpaceId
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _space_service_balance_listing(connection: PoolConnectionProxy) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'db_connected': DBConnector(connection),
                'extracted_booking_edit_mode': ExtractedBookingEditMode(),
                'extracted_booking_timeslots': ExtractedBookingTimeslots(),
                'extracted_pagination': ExtractedPagination(),
                'extracted_space_id': ExtractedSpaceId(),
                'space_service_balance': SpaceServiceBalance(),
                'space_service_balance_listed': SpaceServiceBalanceListed(),
            }
        )
        .with_relations(
            {
                'space_service_balance_listed': {
                    'space_service_balance': [
                        'db_connected',
                        'extracted_space_id',
                        'extracted_booking_timeslots',
                        'extracted_pagination',
                        'extracted_booking_edit_mode',
                    ]
                },
            }
        )
    )


@Resolver('Query.space_service_balance')
@ChainWrapper(read_only=True)
async def resolve_space_service_balance(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of returning space service balance information
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _space_service_balance_listing(conn).resolved(intro)
    return outro.response
