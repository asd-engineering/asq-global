"""
backend.apps.booking.mutations.booking_approve
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.account.extractors.extracted_account_id import (
    ExtractedAccountId,
)
from backend.apps.booking.extractors.extracted_booking_id import (
    ExtractedBookingId,
)
from backend.apps.booking.signals.read import Read
from backend.apps.booking.stores.approved_booking import ApprovedBooking
from backend.apps.booking.stores.deleted_original_booking import (
    DeletedOriginalBooking,
)
from backend.apps.booking.stores.original_booking import OriginalBooking
from backend.apps.booking.stores.specific_booking import SpecificBooking
from backend.apps.booking.validators.refund_preparation import (
    ChangeRequestRefundPreparation,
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
from backend.apps.coupon.stores.used_coupon import UsedCoupon
from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.apps.invoice.stores.created_invoice import CreatedInvoice
from backend.apps.invoice.stores.sent_document import SentDocument
from backend.apps.invoice.stores.specific_invoice import (
    SpecificInvoiceByBookingId,
)
from backend.apps.order.stores.specific_order import SpecificOrderByBookingId
from backend.apps.order_item.stores.all_order_items import (
    AllOrderItemsByBookingId,
)
from backend.apps.organisation_reliability_rating.stores.updated_organisation_rating import (
    UpdatedOrganisationRating,
)
from backend.apps.payment.stores.payment_service import PaymentService
from backend.apps.space.stores.specific_space import SpecificSpaceByBooking
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def approving_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Approving booking flow
    """

    return (
        Reflow()
        .with_components(
            {
                'all_calendars_by_booking_id': AllCalendarsByBookingId(),
                'all_order_items': AllOrderItemsByBookingId(),
                'approved_booking': ApprovedBooking(),
                'calendar_clients': CalendarClients(),
                'change_request_refund_preparation': ChangeRequestRefundPreparation(),
                'created_invoice': CreatedInvoice(),
                'db_connected': DBConnector(connection),
                'deleted_calendar_booking_event': DeletedCalendarBookingEvent(),
                'deleted_original_booking': DeletedOriginalBooking(),
                'extracted_account_id': ExtractedAccountId(),
                'extracted_booking_id': ExtractedBookingId(),
                'multiple_space_calendar_access': MultipleSpaceCalendarAccess(),
                'original_booking': OriginalBooking(),
                'payment_service': PaymentService(),
                'read': Read(),
                'refunded_booking': RefundBooking(),
                'sent_proof_of_payment': SentDocument(),
                'specific_booking': SpecificBooking(),
                'specific_invoice': SpecificInvoiceByBookingId(),
                'specific_order': SpecificOrderByBookingId(),
                'specific_space': SpecificSpaceByBooking(),
                'updated_organisation_rating': UpdatedOrganisationRating(
                    request=request, is_increased=True
                ),
                'used_coupon': UsedCoupon(),
            }
        )
        .with_relations(
            {
                'read': {
                    # set new booking state and status
                    'approved_booking': [
                        'db_connected',
                        {
                            # get booking by ID
                            'specific_booking': [
                                'db_connected',
                                'extracted_booking_id',
                            ],
                            'specific_order': [
                                'db_connected',
                                'extracted_booking_id',
                            ],
                            'specific_space': [
                                'db_connected',
                                'extracted_account_id',
                                'specific_booking',
                            ],
                        },
                    ],
                    # send proof of payment to the user (only for approved change requests or free bookings)
                    'sent_proof_of_payment': [
                        'db_connected',
                        'approved_booking',
                        'specific_order',
                        {
                            'all_order_items': [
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
                        'approved_booking',
                    ],
                    # increase the organisation rating in case of approval by the organisation side
                    'updated_organisation_rating': [
                        'db_connected',
                        'approved_booking',
                    ],
                    # remove original booking when change request approved
                    'deleted_original_booking': [
                        'db_connected',
                        'original_booking',
                        {
                            # execute a refund (if the new booking is cheaper than the original one)
                            'refunded_booking': [
                                'payment_service',
                                {
                                    # prepare refund
                                    'change_request_refund_preparation': [
                                        'db_connected',
                                        {
                                            # get original booking
                                            'original_booking': [
                                                'db_connected',
                                                'extracted_booking_id',
                                            ],
                                        },
                                    ],
                                    # create new proof of payment invoice if refund is allowed
                                    'created_invoice': [
                                        'db_connected',
                                        'change_request_refund_preparation',
                                    ],
                                },
                            ],
                        },
                    ],
                    # delete original booking event from all related external synchronized space calendars
                    'deleted_calendar_booking_event': [
                        'original_booking',
                        {
                            # initialize calendar clients
                            'calendar_clients': [
                                'db_connected',
                                {
                                    # get all synchronized calendars related to the space where booking is cancelled
                                    'all_calendars_by_booking_id': [
                                        'original_booking',
                                        'db_connected',
                                    ],
                                    # get access tokens to all related calendars
                                    'multiple_space_calendar_access': [
                                        'db_connected',
                                        'original_booking',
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


@Resolver('Mutation.booking_approve')
@ChainWrapper
async def booking_approve(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation for booking approving by the vendor
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await approving_flow(conn, ctx).resolved(intro)
    return outro.response
