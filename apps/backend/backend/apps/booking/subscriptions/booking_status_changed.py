"""
backend.apps.booking.subscriptions.booking_status_changed
"""

from asyncio import sleep
from typing import Dict, Any, AsyncGenerator, Optional

from tartiflette import Subscription
from tartiflette.execution.types import ResolveInfo

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.signals.booking_id_read import BookingIdRead
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext
from backend.utils.graphql_subscription_state import GraphQLSubscriptionState


def booking_reading_flow() -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'extracted_booking_id': ExtractedBookingId(),
                'read': BookingIdRead(),
            }
        )
        .with_relations(
            {
                'read': 'extracted_booking_id',
            }
        )
    )


@Subscription('Subscription.wait_for_booking_status')
async def subscribe_and_wait_for_booking_status(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Subscription in charge of generating an event stream related to the booking.
    """

    intro = GraphIntroProtocol(request=args, context=ctx)

    while True:
        outro = await booking_reading_flow().resolved(intro)
        booking_id = outro.response.get('booking_id')

        if booking_id is not None:
            yield {
                'wait_for_booking_status': GraphQLSubscriptionState().bookings.get(
                    booking_id
                )
            }
        else:
            yield {'wait_for_booking_status': None}

        await sleep(10)
