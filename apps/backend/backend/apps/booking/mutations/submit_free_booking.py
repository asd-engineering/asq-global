"""
backend.apps.booking.mutations.submit_free_booking
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.signals.read import Read
from backend.apps.booking.stores.specific_booking import SpecificBooking
from backend.apps.booking.stores.submitted_free_booking import (
    SubmittedFreeBooking,
)
from backend.apps.booking.validators.allowed_free_booking import (
    AllowedFreeBooking,
)
from backend.apps.coupon.stores.used_coupon import UsedCoupon
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.invoice.stores.sent_document import SentDocument
from backend.apps.invoice.stores.specific_invoice import (
    SpecificInvoiceByBookingId,
)
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.apps.order_item.stores.all_order_items import (
    AllOrderItemsByBookingId,
)
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def _submitting_flow(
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
                'allowed_free_booking': AllowedFreeBooking(),
                'db_connected': DBConnector(connection),
                'extracted_booking_id': ExtractedBookingId(),
                'read': Read(),
                'sent_proof_of_payment': SentDocument(),
                'specific_booking': SpecificBooking(),
                'specific_invoice': SpecificInvoiceByBookingId(),
                'specific_order': SpecificOrderByBookingId(),
                'submitted_free_booking': SubmittedFreeBooking(),
                'used_coupon': UsedCoupon(),
            }
        )
        .with_relations(
            {
                'read': {
                    # submit free booking
                    'submitted_free_booking': [
                        {
                            'allowed_free_booking': [
                                'db_connected',
                                'extracted_booking_id',
                            ]
                        },
                        'db_connected',
                        'extracted_booking_id',
                    ],
                    # send proof of payment to the user
                    'sent_proof_of_payment': [
                        'db_connected',
                        {
                            'all_order_items': [
                                'db_connected',
                                'extracted_booking_id',
                            ],
                            # get booking by ID
                            'specific_booking': [
                                'db_connected',
                                'extracted_booking_id',
                            ],
                            'specific_order': [
                                'db_connected',
                                'extracted_booking_id',
                            ],
                            'specific_invoice': [
                                'db_connected',
                                'extracted_booking_id',
                            ],
                        },
                    ],
                    # update discount coupon status (for free bookings)
                    'used_coupon': [
                        'db_connected',
                        'submitted_free_booking',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.submit_free_booking')
@ChainWrapper
async def submit_free_booking(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of submitting the free booking.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _submitting_flow(conn, ctx).resolved(intro)
    return outro.response
