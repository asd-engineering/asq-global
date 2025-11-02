"""
backend.apps.payment.mutations.create_payment_link
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.apps.payment.extractors.extracted_payment_fields import (
    ExtractedPaymentFields,
)
from backend.apps.payment.signals.created import Created
from backend.apps.payment.stores.payment_service import PaymentService
from backend.apps.payment.stores.created_payment_link import CreatedPaymentLink
from backend.apps.payment.stores.updated_payment_deadline import (
    UpdatedPaymentDeadline,
)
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
                'created': Created(),
                'created_payment_link': CreatedPaymentLink(request=request),
                'db_connected': DBConnector(connection),
                'extracted_booking_id': ExtractedBookingId(),
                'extracted_payment_fields': ExtractedPaymentFields(),
                'payment_service': PaymentService(),
                'specific_order': SpecificOrderByBookingId(),
                'updated_payment_deadline': UpdatedPaymentDeadline(),
            }
        )
        .with_relations(
            {
                'created': {
                    'created_payment_link': [
                        'db_connected',
                        'extracted_payment_fields',
                        'payment_service',
                        {
                            'specific_order': [
                                'db_connected',
                                'extracted_booking_id',
                            ],
                        },
                    ],
                    'updated_payment_deadline': [
                        'db_connected',
                        'created_payment_link',
                        'specific_order',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.create_payment_link')
@ChainWrapper
async def create_payment_link(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Resolver in charge of creating a new Mollie payment link.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await _creating_flow(conn, ctx).resolved(intro)
    return outro.response
