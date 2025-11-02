"""
backend.apps.booking.mutations.booking_cancelling
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_cancellation_fields import (
    ExtractedBookingCancellationFields,
)
from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.signals.read import Read
from backend.apps.booking.stores.cancelled_booking import CancelledBooking
from backend.apps.booking.stores.specific_booking import SpecificBooking
from backend.apps.booking.validators.allowed_cancellation import (
    AllowedCancellation,
)
from backend.apps.booking.validators.allowed_refunding import AllowedRefunding
from backend.apps.booking.validators.refund_preparation import (
    RefundPreparation,
)
from backend.apps.booking.validators.refunded_booking import RefundBooking
from backend.apps.calendar.stores.all_calendars import AllCalendarsByBookingId
from backend.apps.calendar.stores.calendar_client import CalendarClients
from backend.apps.calendar.stores.deleted_calendar_event import (
    DeletedCalendarBookingEvent,
)
from backend.apps.calendar.stores.space_calendar_access import (
    MultipleSpaceCalendarAccess,
)
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.invoice.stores.created_invoice import CreatedInvoice
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.apps.order_item.stores.all_order_items import (
    AllOrderItemsByBookingId,
)
from backend.apps.payment.stores.payment_service import PaymentService
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def booking_cancellation_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Booking cancellation flow
    """

    return (
        Reflow()
        .with_components(
            {
                'all_calendars_by_booking_id': AllCalendarsByBookingId(),
                'all_order_items': AllOrderItemsByBookingId(),
                'allowed_cancellation': AllowedCancellation(request=request),
                'allowed_refunding': AllowedRefunding(request=request),
                'calendar_clients': CalendarClients(),
                'cancelled_booking': CancelledBooking(request=request),
                'created_invoice': CreatedInvoice(),
                'db_connected': DBConnector(connection),
                'deleted_calendar_booking_event': DeletedCalendarBookingEvent(),
                'extracted_booking_id': ExtractedBookingId(),
                'extracted_cancellation_fields': ExtractedBookingCancellationFields(),
                'multiple_space_calendar_access': MultipleSpaceCalendarAccess(),
                'payment_service': PaymentService(),
                'read': Read(),
                'refund_preparation': RefundPreparation(),
                'refunded_booking': RefundBooking(),
                'specific_booking': SpecificBooking(),
                'specific_order': SpecificOrderByBookingId(),
            }
        )
        .with_relations(
            {
                'read': {
                    # cancel booking
                    'cancelled_booking': [
                        'db_connected',
                        'extracted_cancellation_fields',
                        {
                            'specific_booking': [
                                'db_connected',
                                'extracted_booking_id',
                            ],
                            # check if cancellation is allowed
                            'allowed_cancellation': [
                                'specific_booking',
                                {
                                    # get order by booking ID
                                    'specific_order': [
                                        'extracted_booking_id',
                                        'db_connected',
                                    ],
                                },
                            ],
                            # execute a refund
                            'refunded_booking': [
                                'payment_service',
                                {
                                    # prepare refund
                                    'refund_preparation': [
                                        {
                                            # check if refund is allowed
                                            'allowed_refunding': [
                                                'specific_booking',
                                                'specific_order',
                                            ],
                                            'all_order_items': [
                                                'db_connected',
                                                'extracted_booking_id',
                                            ],
                                        },
                                        'specific_order',
                                    ],
                                    # create refund invoice if refund is allowed
                                    'created_invoice': [
                                        'db_connected',
                                        'refund_preparation',
                                    ],
                                },
                            ],
                        },
                    ],
                    # delete booking event from all related external synchronized space calendars
                    'deleted_calendar_booking_event': [
                        'cancelled_booking',
                        {
                            # initialize calendar clients
                            'calendar_clients': [
                                'db_connected',
                                {
                                    # get all synchronized calendars related to the space where booking is cancelled
                                    'all_calendars_by_booking_id': [
                                        'cancelled_booking',
                                        'db_connected',
                                    ],
                                    # get access tokens to all related calendars
                                    'multiple_space_calendar_access': [
                                        'db_connected',
                                        'cancelled_booking',
                                    ],
                                },
                            ],
                        },
                        'all_calendars_by_booking_id',
                    ],
                }
            }
        )
    )


@Resolver('Mutation.booking_cancelling')
@ChainWrapper
async def booking_cancelling(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation for booking cancellation
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await booking_cancellation_flow(conn, ctx).resolved(intro)
    return outro.response
