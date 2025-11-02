"""
backend.apps.booking.resolvers.check_refund
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.signals.refund_checked import RefundChecked
from backend.apps.booking.stores.specific_booking import SpecificBooking
from backend.apps.booking.validators.allowed_refunding import AllowedRefunding
from backend.apps.booking.validators.refund_preparation import (
    RefundPreparation,
)
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.apps.order_item.stores.all_order_items import (
    AllOrderItemsByBookingId,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def refunding_check_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'all_order_items': AllOrderItemsByBookingId(),
                'allowed_refunding': AllowedRefunding(request=request),
                'db_connected': DBConnector(connection),
                'extracted_booking_id': ExtractedBookingId(),
                'refund_checked': RefundChecked(),
                'refund_preparation': RefundPreparation(),
                'specific_booking': SpecificBooking(),
                'specific_order': SpecificOrderByBookingId(),
            }
        )
        .with_relations(
            {
                'refund_checked': [
                    {
                        # prepare data for refund
                        'refund_preparation': [
                            {
                                # check if the refund is allowed
                                'allowed_refunding': [
                                    {
                                        # get booking
                                        'specific_booking': [
                                            'db_connected',
                                            'extracted_booking_id',
                                        ],
                                        # get order
                                        'specific_order': [
                                            'extracted_booking_id',
                                            'db_connected',
                                        ],
                                    },
                                ],
                                # get order items
                                'all_order_items': [
                                    'db_connected',
                                    'extracted_booking_id',
                                ],
                            },
                            'specific_order',
                        ]
                    },
                ],
            }
        )
    )


@Resolver('Query.check_refund')
@ChainWrapper(read_only=True)
async def resolve_get_refund_check(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of checking the possibility of the refund.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await refunding_check_flow(conn, ctx).resolved(intro)
    return outro.response
